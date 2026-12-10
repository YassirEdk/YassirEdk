#!/usr/bin/env node
// Cut a WOFF2 font down to the glyphs a card draws, with nothing but Node itself.
//
//   echo '[{"font": "x.woff2", "chars": "Hello", "gpos": true}]' | node subset_fonts.mjs
//   → ["<base64 WOFF>", ...]
//
// The font is decoded (Node's brotli, then the WOFF2 glyf transform is undone),
// every glyph that is not needed is emptied, and the result is written as
// WOFF 1.0 (zlib). Glyph ids never move, so cmap, hmtx, HVAR, GSUB and GPOS
// stay valid as they are; GSUB is followed so ligatures and alternates the
// kept glyphs can turn into are kept as well.
import fs from "node:fs";
import { pathToFileURL } from "node:url";
import zlib from "node:zlib";

const KNOWN = ["cmap", "head", "hhea", "hmtx", "maxp", "name", "OS/2", "post", "cvt ", "fpgm", "glyf", "loca",
  "prep", "CFF ", "VORG", "EBDT", "EBLC", "gasp", "hdmx", "kern", "LTSH", "PCLT", "VDMX", "vhea", "vmtx", "BASE",
  "GDEF", "GPOS", "GSUB", "EBSC", "JSTF", "MATH", "CBDT", "CBLC", "COLR", "CPAL", "SVG ", "sbix", "acnt", "avar",
  "bdat", "bloc", "bsln", "cvar", "fdsc", "feat", "fmtx", "fvar", "gvar", "hsty", "just", "lcar", "mort", "morx",
  "opbd", "prop", "trak", "Zapf", "Silf", "Glat", "Gloc", "Feat", "Sill"];

// ── WOFF2 ────────────────────────────────────────────────────────────────
function decodeWoff2(b) {
  if (b.toString("latin1", 0, 4) !== "wOF2") throw new Error("not a WOFF2 file");
  const n = b.readUInt16BE(12), compressed = b.readUInt32BE(20);
  let p = 48;
  const base128 = () => {
    let v = 0;
    for (let i = 0; i < 5; i++) {
      const c = b[p++];
      v = v * 128 + (c & 127);
      if (!(c & 128)) return v;
    }
    throw new Error("bad UIntBase128");
  };
  const dir = [];
  for (let i = 0; i < n; i++) {
    const flags = b[p++];
    let tag = KNOWN[flags & 63];
    if ((flags & 63) === 63) { tag = b.toString("latin1", p, p + 4); p += 4; }
    const version = flags >> 6, orig = base128();
    const transformed = tag === "glyf" || tag === "loca" ? version === 0 : version !== 0;
    dir.push({ tag, transformed, length: transformed ? base128() : orig });
  }
  const data = zlib.brotliDecompressSync(b.subarray(p, p + compressed));
  const tables = {};
  let off = 0;
  for (const t of dir) {
    tables[t.tag] = { transformed: t.transformed, data: data.subarray(off, off + t.length) };
    off += t.length;
  }
  if (tables.hmtx?.transformed) throw new Error("transformed hmtx is not supported");
  const glyphs = tables.glyf.transformed ? untransformGlyf(tables.glyf.data) : splitGlyf(tables);
  const out = {};
  for (const [tag, t] of Object.entries(tables)) if (tag !== "glyf" && tag !== "loca") out[tag] = Buffer.from(t.data);
  return { tables: out, glyphs };
}

function read255(s, st) {
  const code = s[st.p++];
  if (code === 253) { const v = s.readUInt16BE(st.p); st.p += 2; return v; }
  if (code === 255) return s[st.p++] + 253;
  if (code === 254) return s[st.p++] + 506;
  return code;
}

function untransformGlyf(t) {
  const numGlyphs = t.readUInt16BE(4);
  let off = 36;
  const [nContourS, nPointsS, flagS, glyphS, compositeS, bboxS, instrS] = Array.from({ length: 7 }, (_, i) => {
    const size = t.readUInt32BE(8 + 4 * i), s = t.subarray(off, off + size);
    off += size;
    return s;
  });
  const pts = { p: 0 }, gs = { p: 0 };
  let pc = 0, pf = 0, pComp = 0, pIns = 0, pBox = ((numGlyphs + 31) >> 5) << 2;
  const sign = (flag, v) => (flag & 1 ? v : -v);
  const glyphs = [];
  for (let gid = 0; gid < numGlyphs; gid++) {
    const nContours = nContourS.readInt16BE(pc); pc += 2;
    const explicitBox = bboxS[gid >> 3] & (0x80 >> (gid & 7));
    const readBox = () => { const v = [0, 2, 4, 6].map((k) => bboxS.readInt16BE(pBox + k)); pBox += 8; return v; };
    if (nContours === 0) { glyphs.push(Buffer.alloc(0)); continue; }
    if (nContours > 0) {
      const endPts = [];
      let total = 0;
      for (let c = 0; c < nContours; c++) { total += read255(nPointsS, pts); endPts.push(total - 1); }
      const xs = [], ys = [], on = [];
      let x = 0, y = 0;
      for (let i = 0; i < total; i++) {
        let flag = flagS[pf++];
        on.push(!(flag >> 7));
        flag &= 0x7f;
        const d = glyphS.subarray(gs.p, gs.p + (flag < 84 ? 1 : flag < 120 ? 2 : flag < 124 ? 3 : 4));
        gs.p += d.length;
        let dx, dy;
        if (flag < 10) { dx = 0; dy = sign(flag, ((flag & 14) << 7) + d[0]); }
        else if (flag < 20) { dx = sign(flag, (((flag - 10) & 14) << 7) + d[0]); dy = 0; }
        else if (flag < 84) {
          const f = flag - 20;
          dx = sign(flag, 1 + (f & 0x30) + (d[0] >> 4));
          dy = sign(flag >> 1, 1 + ((f & 0x0c) << 2) + (d[0] & 0x0f));
        } else if (flag < 120) {
          const f = flag - 84;
          dx = sign(flag, 1 + (Math.floor(f / 12) << 8) + d[0]);
          dy = sign(flag >> 1, 1 + (((f % 12) >> 2) << 8) + d[1]);
        } else if (flag < 124) {
          dx = sign(flag, (d[0] << 4) + (d[1] >> 4));
          dy = sign(flag >> 1, ((d[1] & 0x0f) << 8) + d[2]);
        } else {
          dx = sign(flag, (d[0] << 8) + d[1]);
          dy = sign(flag >> 1, (d[2] << 8) + d[3]);
        }
        x += dx; y += dy;
        xs.push(x); ys.push(y);
      }
      const nIns = read255(glyphS, gs);
      const ins = instrS.subarray(pIns, pIns + nIns); pIns += nIns;
      const box = explicitBox ? readBox()
        : [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
      glyphs.push(encodeSimple(endPts, xs, ys, on, ins, box));
    } else {
      const start = pComp;
      let flags, haveIns = false;
      do {
        flags = compositeS.readUInt16BE(pComp);
        pComp += 4 + (flags & 0x0001 ? 4 : 2);
        if (flags & 0x0008) pComp += 2;
        else if (flags & 0x0040) pComp += 4;
        else if (flags & 0x0080) pComp += 8;
        if (flags & 0x0100) haveIns = true;
      } while (flags & 0x0020);
      const parts = [glyphHeader(-1, readBox()), compositeS.subarray(start, pComp)];
      if (haveIns) {
        const nIns = read255(glyphS, gs), len = Buffer.alloc(2);
        len.writeUInt16BE(nIns);
        parts.push(len, instrS.subarray(pIns, pIns + nIns)); pIns += nIns;
      }
      glyphs.push(Buffer.concat(parts));
    }
  }
  return glyphs;
}

function splitGlyf(tables) {
  const n = tables.maxp.data.readUInt16BE(4), long = tables.head.data.readInt16BE(50) === 1;
  const loca = tables.loca.data, at = (i) => (long ? loca.readUInt32BE(4 * i) : loca.readUInt16BE(2 * i) * 2);
  return Array.from({ length: n }, (_, i) => Buffer.from(tables.glyf.data.subarray(at(i), at(i + 1))));
}

function glyphHeader(nContours, box) {
  const h = Buffer.alloc(10);
  h.writeInt16BE(nContours, 0);
  box.forEach((v, i) => h.writeInt16BE(v, 2 + 2 * i));
  return h;
}

function encodeSimple(endPts, xs, ys, on, ins, box) {
  const head = Buffer.alloc(2 * endPts.length + 2);
  endPts.forEach((e, i) => head.writeUInt16BE(e, 2 * i));
  head.writeUInt16BE(ins.length, 2 * endPts.length);
  const flags = [], xb = [], yb = [];
  let px = 0, py = 0;
  for (let i = 0; i < xs.length; i++) {
    let f = on[i] ? 0x01 : 0;
    const dx = xs[i] - px, dy = ys[i] - py;
    px = xs[i]; py = ys[i];
    if (dx === 0) f |= 0x10;
    else if (Math.abs(dx) <= 255) { f |= 0x02 | (dx > 0 ? 0x10 : 0); xb.push(Math.abs(dx)); }
    else xb.push((dx >> 8) & 0xff, dx & 0xff);
    if (dy === 0) f |= 0x20;
    else if (Math.abs(dy) <= 255) { f |= 0x04 | (dy > 0 ? 0x20 : 0); yb.push(Math.abs(dy)); }
    else yb.push((dy >> 8) & 0xff, dy & 0xff);
    flags.push(f);
  }
  return Buffer.concat([glyphHeader(endPts.length, box), head, ins, Buffer.from(flags), Buffer.from(xb), Buffer.from(yb)]);
}

// ── what to keep ─────────────────────────────────────────────────────────
function cmapLookup(cmap) {
  const n = cmap.readUInt16BE(2);
  let best = null;
  for (let i = 0; i < n; i++) {
    const pid = cmap.readUInt16BE(4 + 8 * i), eid = cmap.readUInt16BE(6 + 8 * i), off = cmap.readUInt32BE(8 + 8 * i);
    const fmt = cmap.readUInt16BE(off);
    const score = fmt === 12 ? 3 : fmt === 4 && pid === 3 && eid === 1 ? 2 : fmt === 4 ? 1 : 0;
    if (score && (!best || score > best.score)) best = { off, fmt, score };
  }
  if (!best) throw new Error("no usable cmap");
  const t = best.off;
  if (best.fmt === 12) {
    const groups = cmap.readUInt32BE(t + 12);
    return (c) => {
      for (let g = 0; g < groups; g++) {
        const o = t + 16 + 12 * g, s = cmap.readUInt32BE(o), e = cmap.readUInt32BE(o + 4);
        if (c >= s && c <= e) return cmap.readUInt32BE(o + 8) + (c - s);
      }
      return 0;
    };
  }
  const seg = cmap.readUInt16BE(t + 6) / 2;
  const ends = t + 14, starts = ends + 2 * seg + 2, deltas = starts + 2 * seg, ranges = deltas + 2 * seg;
  return (c) => {
    for (let i = 0; i < seg; i++) {
      if (c > cmap.readUInt16BE(ends + 2 * i)) continue;
      const s = cmap.readUInt16BE(starts + 2 * i);
      if (c < s) return 0;
      const delta = cmap.readInt16BE(deltas + 2 * i), ro = cmap.readUInt16BE(ranges + 2 * i);
      if (!ro) return (c + delta) & 0xffff;
      const g = cmap.readUInt16BE(ranges + 2 * i + ro + 2 * (c - s));
      return g ? (g + delta) & 0xffff : 0;
    }
    return 0;
  };
}

function coverage(b, off) {
  const fmt = b.readUInt16BE(off), out = [];
  if (fmt === 1) for (let i = 0, n = b.readUInt16BE(off + 2); i < n; i++) out.push(b.readUInt16BE(off + 4 + 2 * i));
  else for (let r = 0, n = b.readUInt16BE(off + 2); r < n; r++) {
    const o = off + 4 + 6 * r;
    for (let g = b.readUInt16BE(o); g <= b.readUInt16BE(o + 2); g++) out.push(g);
  }
  return out;
}

// Adds to `keep` every glyph a GSUB lookup can turn kept glyphs into.
function gsubClosure(b, keep) {
  const list = b.readUInt16BE(8), subtables = [];
  for (let l = 0, n = b.readUInt16BE(list); l < n; l++) {
    const lk = list + b.readUInt16BE(list + 2 + 2 * l), type = b.readUInt16BE(lk);
    for (let s = 0, m = b.readUInt16BE(lk + 4); s < m; s++) {
      let st = lk + b.readUInt16BE(lk + 6 + 2 * s), ty = type;
      if (ty === 7) { ty = b.readUInt16BE(st + 2); st += b.readUInt32BE(st + 4); }
      if (ty >= 1 && ty <= 4) subtables.push([ty, st]);
    }
  }
  for (let grew = true; grew;) {
    grew = false;
    const add = (g) => { if (!keep.has(g)) { keep.add(g); grew = true; } };
    for (const [ty, st] of subtables) {
      const cov = coverage(b, st + b.readUInt16BE(st + 2)), fmt = b.readUInt16BE(st);
      cov.forEach((g, i) => {
        if (!keep.has(g)) return;
        if (ty === 1) add(fmt === 1 ? (g + b.readInt16BE(st + 4)) & 0xffff : b.readUInt16BE(st + 6 + 2 * i));
        else if (ty === 2 || ty === 3) {
          const set = st + b.readUInt16BE(st + 6 + 2 * i);
          for (let k = 0, n = b.readUInt16BE(set); k < n; k++) add(b.readUInt16BE(set + 2 + 2 * k));
        } else {
          const set = st + b.readUInt16BE(st + 6 + 2 * i);
          for (let k = 0, n = b.readUInt16BE(set); k < n; k++) {
            const lig = set + b.readUInt16BE(set + 2 + 2 * k), comps = b.readUInt16BE(lig + 2);
            let all = true;
            for (let c = 0; c < comps - 1; c++) if (!keep.has(b.readUInt16BE(lig + 4 + 2 * c))) all = false;
            if (all) add(b.readUInt16BE(lig));
          }
        }
      });
    }
  }
}

function compositeClosure(glyphs, keep) {
  const todo = [...keep];
  while (todo.length) {
    const g = glyphs[todo.pop()];
    if (!g || g.length < 10 || g.readInt16BE(0) >= 0) continue;
    let p = 10, flags;
    do {
      flags = g.readUInt16BE(p);
      const comp = g.readUInt16BE(p + 2);
      if (!keep.has(comp)) { keep.add(comp); todo.push(comp); }
      p += 4 + (flags & 0x0001 ? 4 : 2) + (flags & 0x0008 ? 2 : flags & 0x0040 ? 4 : flags & 0x0080 ? 8 : 0);
    } while (flags & 0x0020);
  }
}

function subsetGvar(g, keep) {
  const axes = g.readUInt16BE(4), nShared = g.readUInt16BE(6), sharedOff = g.readUInt32BE(8);
  const count = g.readUInt16BE(12), long = g.readUInt16BE(14) & 1, dataOff = g.readUInt32BE(16);
  const at = (i) => (long ? g.readUInt32BE(20 + 4 * i) : g.readUInt16BE(20 + 2 * i) * 2);
  const shared = g.subarray(sharedOff, sharedOff + nShared * axes * 2);
  const head = Buffer.alloc(20 + 4 * (count + 1));
  head.writeUInt16BE(1, 0); head.writeUInt16BE(axes, 4); head.writeUInt16BE(nShared, 6);
  head.writeUInt32BE(head.length, 8); head.writeUInt16BE(count, 12); head.writeUInt16BE(1, 14);
  head.writeUInt32BE(head.length + shared.length + (shared.length & 1), 16);
  const body = [];
  let o = 0;
  for (let i = 0; i < count; i++) {
    head.writeUInt32BE(o, 20 + 4 * i);
    if (!keep.has(i)) continue;
    const d = g.subarray(dataOff + at(i), dataOff + at(i + 1));
    body.push(d, Buffer.alloc(d.length & 1));
    o += d.length + (d.length & 1);
  }
  head.writeUInt32BE(o, 20 + 4 * count);
  return Buffer.concat([head, shared, Buffer.alloc(shared.length & 1), ...body]);
}

// ── GPOS: keep only the kerning, only between kept glyphs ────────────────
// Pair adjustments keep their device tables (the weight-dependent kerning
// deltas, which point into GDEF's variation store), so kerning still follows
// the weight axis. mark/mkmk go: nothing the cards draw stacks accents.
const popcount = (v) => { let n = 0; for (; v; v &= v - 1) n++; return n; };

function deviceSize(b, off) {
  const span = b.readUInt16BE(off + 2) - b.readUInt16BE(off) + 1, fmt = b.readUInt16BE(off + 4);
  const bits = { 1: 2, 2: 4, 3: 8 }[fmt];
  return bits ? 6 + 2 * Math.ceil((span * bits) / 16) : 6;
}

function classDef(b, off) {
  const m = new Map();
  if (b.readUInt16BE(off) === 1) {
    const start = b.readUInt16BE(off + 2);
    for (let i = 0, n = b.readUInt16BE(off + 4); i < n; i++) m.set(start + i, b.readUInt16BE(off + 6 + 2 * i));
  } else for (let r = 0, n = b.readUInt16BE(off + 2); r < n; r++) {
    const o = off + 4 + 6 * r;
    for (let g = b.readUInt16BE(o); g <= b.readUInt16BE(o + 2); g++) m.set(g, b.readUInt16BE(o + 4));
  }
  return (g) => m.get(g) || 0;
}

function classDefBlock(pairs) {
  const ranges = [];
  for (const [g, c] of pairs) {
    const last = ranges[ranges.length - 1];
    if (last && last[1] === g - 1 && last[2] === c) last[1] = g;
    else ranges.push([g, g, c]);
  }
  return [2, ranges.length, ...ranges.flat()];
}

// Blocks of uint16 items: a number, {ref: block} (offset to that block) or
// {dev: offset in the old table, rel: block} (offset, from the start of block
// `rel`, to a copy of that device table).
function assemble(blocks, b) {
  const devs = new Map();
  for (const bl of blocks) for (const it of bl) if (typeof it === "object" && "dev" in it) devs.set(it.dev, 0);
  const pos = [];
  let o = 0;
  for (const bl of blocks) { pos.push(o); o += 2 * bl.length; }
  for (const off of devs.keys()) { devs.set(off, o); o += deviceSize(b, off); }
  const buf = Buffer.alloc(o);
  blocks.forEach((bl, i) => bl.forEach((it, k) => {
    const v = typeof it === "number" ? it : "ref" in it ? pos[it.ref] : devs.get(it.dev) - pos[it.rel];
    if (v > 0xffff) throw new Error("offset overflow");
    buf.writeUInt16BE(v, pos[i] + 2 * k);
  }));
  for (const [off, at] of devs) b.copy(buf, at, off, off + deviceSize(b, off));
  return buf;
}

function pairPos(b, st, keep) {
  const fmt = b.readUInt16BE(st), cov = coverage(b, st + b.readUInt16BE(st + 2));
  const vf1 = b.readUInt16BE(st + 4), vf2 = b.readUInt16BE(st + 6);
  const s1 = 2 * popcount(vf1), s2 = 2 * popcount(vf2);
  // device offsets count from the PairSet in format 1, from the subtable in format 2
  const record = (at, vf, base, rel) => {
    const out = [];
    for (let bit = 1; bit <= 0x80; bit <<= 1) {
      if (!(vf & bit)) continue;
      const v = b.readUInt16BE(at); at += 2;
      out.push(bit >= 0x10 && v ? { dev: base + v, rel } : v);
    }
    return out;
  };
  if (fmt === 1) {
    const firsts = [];
    cov.forEach((g, i) => {
      if (!keep.has(g)) return;
      const set = st + b.readUInt16BE(st + 10 + 2 * i), recs = [];
      for (let k = 0, n = b.readUInt16BE(set); k < n; k++) {
        const r = set + 2 + k * (2 + s1 + s2);
        const rel = 2 + firsts.length;
        if (keep.has(b.readUInt16BE(r))) recs.push(b.readUInt16BE(r), ...record(r + 2, vf1, set, rel), ...record(r + 2 + s1, vf2, set, rel));
      }
      if (recs.length) firsts.push([g, recs]);
    });
    if (!firsts.length) return null;
    return assemble([
      [1, { ref: 1 }, vf1, vf2, firsts.length, ...firsts.map((_, i) => ({ ref: 2 + i }))],
      [1, firsts.length, ...firsts.map((f) => f[0])],
      ...firsts.map(([, recs]) => [recs.length / (1 + popcount(vf1) + popcount(vf2)), ...recs]),
    ], b);
  }
  const cd1 = classDef(b, st + b.readUInt16BE(st + 8)), cd2 = classDef(b, st + b.readUInt16BE(st + 10));
  const c2n = b.readUInt16BE(st + 14);
  const firsts = cov.filter((g) => keep.has(g));
  if (!firsts.length) return null;
  const renumber = (classes) => {
    const used = [...new Set(classes)].filter((c) => c).sort((x, y) => x - y);
    return { old: [0, ...used], map: new Map([[0, 0], ...used.map((c, i) => [c, i + 1])]) };
  };
  const k1 = renumber(firsts.map(cd1)), kept = [...keep].sort((x, y) => x - y), k2 = renumber(kept.map(cd2));
  const matrix = [];
  for (const o1 of k1.old) for (const o2 of k2.old) {
    const at = st + 16 + (o1 * c2n + o2) * (s1 + s2);
    matrix.push(...record(at, vf1, st, 0), ...record(at + s1, vf2, st, 0));
  }
  return assemble([
    [2, { ref: 1 }, vf1, vf2, { ref: 2 }, { ref: 3 }, k1.old.length, k2.old.length, ...matrix],
    [1, firsts.length, ...firsts],
    classDefBlock(firsts.filter((g) => cd1(g)).map((g) => [g, k1.map.get(cd1(g))])),
    classDefBlock(kept.filter((g) => cd2(g)).map((g) => [g, k2.map.get(cd2(g))])),
  ], b);
}

function subsetGpos(b, keep) {
  const fl = b.readUInt16BE(6), ll = b.readUInt16BE(8), kern = new Set();
  for (let i = 0, n = b.readUInt16BE(fl); i < n; i++) {
    if (b.toString("latin1", fl + 2 + 6 * i, fl + 6 + 6 * i) !== "kern") continue;
    const fo = fl + b.readUInt16BE(fl + 6 + 6 * i);
    for (let k = 0, m = b.readUInt16BE(fo + 2); k < m; k++) kern.add(b.readUInt16BE(fo + 4 + 2 * k));
  }
  const lookups = [];
  for (const l of [...kern].sort((x, y) => x - y)) {
    const lo = ll + b.readUInt16BE(ll + 2 + 2 * l), type = b.readUInt16BE(lo), flag = b.readUInt16BE(lo + 2);
    const n = b.readUInt16BE(lo + 4), subs = [];
    for (let s = 0; s < n; s++) {
      let st = lo + b.readUInt16BE(lo + 6 + 2 * s), ty = type;
      if (ty === 9) { ty = b.readUInt16BE(st + 2); st += b.readUInt32BE(st + 4); }
      const sub = ty === 2 ? pairPos(b, st, keep) : null;
      if (sub) subs.push(sub);
    }
    if (subs.length) lookups.push({ flag, filter: flag & 0x10 ? b.readUInt16BE(lo + 6 + 2 * n) : null, subs });
  }
  if (!lookups.length) return null;
  const u16 = (...v) => { const x = Buffer.alloc(2 * v.length); v.forEach((n, i) => x.writeUInt16BE(n, 2 * i)); return x; };
  const tag = (t) => Buffer.from(t, "latin1");
  // ScriptList: DFLT and latn share one script whose default language system turns on feature 0
  const scripts = Buffer.concat([u16(2), tag("DFLT"), u16(14), tag("latn"), u16(14), u16(4, 0), u16(0, 0xffff, 1, 0)]);
  const features = Buffer.concat([u16(1), tag("kern"), u16(8), u16(0, lookups.length, ...lookups.map((_, i) => i))]);
  const tables = lookups.map(({ flag, filter, subs }) => {
    const head = 6 + 2 * subs.length + (filter === null ? 0 : 2), offs = [];
    let o = head;
    for (const s of subs) { offs.push(o); o += s.length; }
    return Buffer.concat([u16(2, flag, subs.length, ...offs), filter === null ? Buffer.alloc(0) : u16(filter), ...subs]);
  });
  const offs = [];
  let o = 2 + 2 * tables.length;
  for (const t of tables) { offs.push(o); o += t.length; }
  const list = Buffer.concat([u16(tables.length, ...offs), ...tables]);
  if (10 + scripts.length + features.length + list.length > 0xffff) throw new Error("GPOS too large");
  return Buffer.concat([u16(1, 0, 10, 10 + scripts.length, 10 + scripts.length + features.length), scripts, features, list]);
}

// ── WOFF 1.0 ─────────────────────────────────────────────────────────────
function woff(tables) {
  const tags = Object.keys(tables).sort(), n = tags.length, entries = [], blobs = [];
  let sfnt = 12 + 16 * n, off = 44 + 20 * n;
  for (const tag of tags) {
    const raw = tables[tag], padded = Buffer.concat([raw, Buffer.alloc((4 - (raw.length % 4)) % 4)]);
    let sum = 0;
    for (let i = 0; i < padded.length; i += 4) sum = (sum + padded.readUInt32BE(i)) >>> 0;
    const z = zlib.deflateSync(raw, { level: 9 }), data = z.length < raw.length ? z : raw;
    entries.push([tag, off, data.length, raw.length, sum]);
    const pad = Buffer.alloc((4 - (data.length % 4)) % 4);
    blobs.push(data, pad);
    off += data.length + pad.length;
    sfnt += padded.length;
  }
  const h = Buffer.alloc(44 + 20 * n);
  h.write("wOFF", 0, "latin1"); h.writeUInt32BE(0x00010000, 4); h.writeUInt32BE(off, 8);
  h.writeUInt16BE(n, 12); h.writeUInt32BE(sfnt, 16); h.writeUInt16BE(1, 20);
  entries.forEach(([tag, o, c, r, s], i) => {
    const p = 44 + 20 * i;
    h.write(tag, p, "latin1"); h.writeUInt32BE(o, p + 4); h.writeUInt32BE(c, p + 8);
    h.writeUInt32BE(r, p + 12); h.writeUInt32BE(s, p + 16);
  });
  return Buffer.concat([h, ...blobs]);
}

function subset({ font, chars, gpos }) {
  const { tables, glyphs } = decodeWoff2(fs.readFileSync(font));
  const lookup = cmapLookup(tables.cmap), keep = new Set([0]);
  for (const ch of new Set(chars + " ")) { const g = lookup(ch.codePointAt(0)); if (g) keep.add(g); }
  if (tables.GSUB) gsubClosure(tables.GSUB, keep);
  compositeClosure(glyphs, keep);

  const parts = [], loca = Buffer.alloc(4 * (glyphs.length + 1));
  let o = 0;
  glyphs.forEach((g, i) => {
    loca.writeUInt32BE(o, 4 * i);
    if (!keep.has(i) || !g.length) return;
    parts.push(g, Buffer.alloc((4 - (g.length % 4)) % 4));
    o += g.length + ((4 - (g.length % 4)) % 4);
  });
  loca.writeUInt32BE(o, 4 * glyphs.length);
  const out = { ...tables, glyf: Buffer.concat(parts), loca };
  out.head = Buffer.from(tables.head); out.head.writeInt16BE(1, 50);
  if (out.gvar) out.gvar = subsetGvar(tables.gvar, keep);
  out.post = Buffer.from(tables.post.subarray(0, 32)); out.post.writeUInt32BE(0x00030000, 0);
  delete out.DSIG; delete out.hdmx; delete out.LTSH; delete out.VDMX;
  if (out.GPOS && gpos !== "full") {
    const kern = gpos ? subsetGpos(tables.GPOS, keep) : null;
    if (kern) out.GPOS = kern;
    else delete out.GPOS;
  }
  return woff(out).toString("base64");
}

export { decodeWoff2, subset };

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const jobs = JSON.parse(fs.readFileSync(0, "utf8"));
  process.stdout.write(JSON.stringify(jobs.map(subset)));
}
