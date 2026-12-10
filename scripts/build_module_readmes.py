#!/usr/bin/env python3
"""Cards for the READMEs of my Odoo modules, in the profile README's design:
the same fonts, palette, icons and motion, drawn with build_assets.py's helpers.

    python scripts/build_module_readmes.py [repo ...]

Each repository's cards go into its own docs/readme/, light and dark. ODOO is
the folder the module repositories are cloned in (default: ../Odoo, beside
this repository); with no argument, all four are built.
"""
import math
import os
import sys

import build_assets as kit
from build_assets import MONO, THEMES, bicon, doc, frame, licon, mix, pct, text, width, wrap

ODOO = os.environ.get("ODOO", os.path.join(os.path.dirname(kit.ROOT), "Odoo"))
SITE = "https://eddakhouche-prtfl.vercel.app/"
EXTRA = {"dark": dict(red="#F87171", blue="#7DA2F8"), "light": dict(red="#B91C1C", blue="#1D4ED8")}
ODOO_C, PY_C, PG_C = "#C26FB1", "#4B8BBE", "#6E9FE0"
FADE_CSS = (".t{animation:tin .8s cubic-bezier(.22,1,.36,1) backwards}"
            "@keyframes tin{from{opacity:0;transform:translateY(10px)}}")


def c(p, key):
    """A palette colour by name; red and blue join the profile's five."""
    return p[key] if key in p else EXTRA[p["name"]][key]


def on(p):
    """Ink that reads on the primary colour."""
    return p["bg"] if p["name"] == "dark" else "#FFFFFF"


def box(x, y, w, h, p, r=14, fill=None, extra=""):
    return ('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%s" fill="%s" stroke="%s"%s/>'
            % (x, y, w, h, r, fill or p["card"], p["border"], (" " + extra) if extra else ""))


def icon_box(icon, x, y, col, size=30, isz=16):
    return ('<rect x="%.2f" y="%.2f" width="%d" height="%d" rx="8" fill="%s" fill-opacity=".12" stroke="%s" '
            'stroke-opacity=".35"/>' % (x, y, size, size, col, col) +
            licon(icon, x + (size - isz) / 2, y + (size - isz) / 2, isz, col))


def pill(x, y, label, col, size=10.5, h=18, anchor="start"):
    """A small tinted pill; with anchor="end", x is its right edge. Returns (svg, width)."""
    w = width(label, "sans", size, 600) + 16
    if anchor == "end":
        x -= w
    return ('<rect x="%.2f" y="%.2f" width="%.2f" height="%d" rx="%.1f" fill="%s" fill-opacity=".14" stroke="%s" '
            'stroke-opacity=".4"/>' % (x, y, w, h, h / 2, col, col) +
            text(x + 8, y + h / 2 + size * 0.36, label, "sans", size, 600, col)), w


def window(t0, t1, T, fade=0.35, peak=1.0):
    """Keyframes: hidden, shown from t0 to t1, hidden again."""
    return ("0%%,%s{opacity:0}%s,%s{opacity:%s}%s,100%%{opacity:0}"
            % (pct(max(t0 - fade, 0), T), pct(t0, T), pct(t1, T), peak, pct(min(t1 + fade, T), T)))


def polyline_timing(pts, v, dwell, rest, first_dwell=None):
    """Arrival times at each point for a dot moving at v px/s that stops at
    every point; returns (arrivals, T, keyTimes, keyPoints) for animateMotion."""
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    L, arrive, t = cum[-1], [], 0.0
    for i in range(len(pts)):
        if i:
            t += (cum[i] - cum[i - 1]) / v
        arrive.append(t)
        t += first_dwell if (i == 0 and first_dwell is not None) else (dwell if i < len(pts) - 1 else 0)
    T = t + rest
    kt, kp = [], []
    for i, a in enumerate(arrive):
        stay = first_dwell if (i == 0 and first_dwell is not None) else (dwell if i < len(pts) - 1 else 0)
        kt.append(a / T)
        kp.append(cum[i] / L)
        if stay:
            kt.append((a + stay) / T)
            kp.append(cum[i] / L)
    if kt[-1] < 1:
        kt.append(1.0)
        kp.append(1.0)
    return arrive, T, ";".join("%.4f" % k for k in kt), ";".join("%.4f" % k for k in kp)


def fact_end(facts):
    x = 36
    for f in facts:
        x += 21 + width(f[1], "sans", 13.5, 400) + 22
    return x - 22


# ── Cards shared by every module ───────────────────────────────────────────
def features(p, items, alt, cols=3):
    """Tiles with an icon, a title and a few lines; a ring lights each in turn."""
    W, PAD, gap = 880, 24, 12
    colw = (W - 2 * PAD - (cols - 1) * gap) / cols
    tw = colw - 36
    laid = []
    for icon, ttl, desc, key in items:
        assert width(ttl, "sans", 15, 600) <= tw, ttl
        lines = wrap(desc, tw, "sans", 13)
        assert len(lines) <= 4, (ttl, len(lines))
        laid.append((icon, ttl, lines, c(p, key)))
    tiles, y, n = [], PAD, 0
    for row in range(0, len(laid), cols):
        h = 18 + 30 + 26 + 19 * max(len(l[2]) for l in laid[row:row + cols]) + 12
        for k, (icon, ttl, lines, col) in enumerate(laid[row:row + cols]):
            x = PAD + k * (colw + gap)
            g = [box(x, y, colw, h, p),
                 '<rect class="hi" style="animation-delay:%.1fs" x="%.2f" y="%.2f" width="%.2f" height="%d" rx="14" '
                 'fill="none" stroke="%s" stroke-width="1.25"/>' % (1.2 + n * 1.1, x, y, colw, h, col),
                 icon_box(icon, x + 18, y + 18, col),
                 text(x + 18, y + 70, ttl, "sans", 15, 600, p["fg"])]
            g += [text(x + 18, y + 93 + 19 * j, line, "sans", 13, 400, p["muted"]) for j, line in enumerate(lines)]
            tiles.append('<g class="t" style="animation-delay:%.2fs">%s</g>' % (0.15 + n * 0.08, "".join(g)))
            n += 1
        y += h + gap
    H = int(round(y - gap + PAD))
    face, ecss = frame(W, H, 20, p, fill=p["bg"], dur=16)
    css = (ecss + FADE_CSS + ".hi{opacity:0;animation:hi %.1fs ease-in-out infinite}"
           "@keyframes hi{0%%,100%%{opacity:0}3%%,7%%{opacity:.75}12%%{opacity:0}}" % (n * 1.1 + 2))
    return doc(W, H, face + "".join(tiles), alt, css)


def flow(p, steps, cols, alt, states=None, states_label="ORDER STATES"):
    """Numbered steps in rows that turn back on themselves (1 to 4, then 5
    back to 8 underneath). A dot runs the route and lights each step."""
    W, PAD, gx, gy = 880, 24, 26, 34
    n = len(steps)
    nrows = -(-n // cols)
    tw = (W - 2 * PAD - (cols - 1) * gx) / cols
    inner = tw - 32
    laid = []
    for st in steps:
        assert width(st["title"], "sans", 15, 600) <= inner - 36, st["title"]
        how = wrap(st["how"], inner, "mono", 10.5)
        res = wrap(st["result"], inner - 18, "sans", 12.5, 500)
        laid.append((st, how, res))
    pos, y = [], PAD
    for r in range(nrows):
        chunk = laid[r * cols:(r + 1) * cols]
        mh = max(len(h_) for _, h_, _ in chunk)
        mr = max(len(r_) for _, _, r_ in chunk)
        yres = 84 + 15 * (mh - 1) + 25
        h = yres + 17 * (mr - 1) + 18
        for i in range(len(chunk)):
            col = i if r % 2 == 0 else cols - 1 - i
            pos.append((PAD + col * (tw + gx), y, h, yres))
        y += h + gy
    y -= gy
    pts = [(x + tw / 2, y_ + h / 2) for x, y_, h, _ in pos]
    arrive, T, kt, kp = polyline_timing(pts, 240.0, 1.1, 1.4)
    dwell = 1.1
    route = "M" + " L".join("%.1f %.1f" % q for q in pts)
    defs = ('<radialGradient id="dotg"><stop offset="0" stop-color="%s" stop-opacity=".7"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (p["primary"], p["primary"]))
    body = ['<path class="dash" d="%s" fill="none" stroke="%s" stroke-opacity=".55" stroke-width="1.5" '
            'stroke-dasharray="3 6" stroke-linecap="round"/>' % (route, p["primary"])]
    for r_, fill in ((13, "url(#dotg)"), (4, p["primary"])):
        body.append('<circle r="%d" fill="%s"><animateMotion dur="%.2fs" repeatCount="indefinite" calcMode="linear" '
                    'keyTimes="%s" keyPoints="%s" path="%s"/></circle>' % (r_, fill, T, kt, kp, route))
    css = [FADE_CSS, ".dash{animation:dash 1.2s linear infinite}@keyframes dash{to{stroke-dashoffset:-9}}"]
    for i, ((st, how, res), (x, y_, h, yres)) in enumerate(zip(laid, pos)):
        col = c(p, st["tone"])
        pl, _ = pill(x + tw - 14, y_ + 12, st["who"], col, anchor="end")
        g = [box(x, y_, tw, h, p),
             '<rect class="r%d" x="%.2f" y="%.2f" width="%.2f" height="%d" rx="14" fill="%s" fill-opacity=".06" '
             'stroke="%s" stroke-width="1.5"/>' % (i, x, y_, tw, h, col, col),
             text(x + 16, y_ + 25, "%02d" % (i + 1), "mono", 11, 400, p["primary"]),
             pl,
             icon_box(st["icon"], x + 16, y_ + 38, col, 28, 15),
             text(x + 52, y_ + 57, st["title"], "sans", 15, 600, p["fg"])]
        g += [text(x + 16, y_ + 84 + 15 * j, line, "mono", 10.5, 400, p["muted"]) for j, line in enumerate(how)]
        g.append(licon("corner-down-right", x + 16, y_ + yres - 10, 12, col))
        g += [text(x + 34, y_ + yres + 17 * j, line, "sans", 12.5, 500, p["fg"]) for j, line in enumerate(res)]
        body.append('<g class="t" style="animation-delay:%.2fs">%s</g>' % (0.1 + i * 0.07, "".join(g)))
        a = arrive[i]
        css.append(".r%d{opacity:0;animation:r%d %.2fs linear infinite}@keyframes r%d{%s}"
                   % (i, i, T, i, window(a, a + dwell + 0.2, T, 0.3)))
    H = y + PAD
    if states:
        sy = y + 30
        body.append(text(PAD, sy + 13.5, states_label, "mono", 10.5, 400, p["subtle"], ls=.8))
        x = PAD + len(states_label) * 10.5 * kit.MONO_RATIO + 18
        S = len(states) * 0.9 + 1.6
        for k, (label, key) in enumerate(states):
            col = c(p, key)
            pl, w = pill(x, sy, label, col, 11.5, 20)
            body.append(pl + '<rect class="s%d" x="%.2f" y="%.2f" width="%.2f" height="24" rx="12" fill="none" '
                        'stroke="%s" stroke-width="1.5"/>' % (k, x - 2, sy - 2, w + 4, col))
            css.append(".s%d{opacity:0;animation:s%d %.2fs linear infinite}@keyframes s%d{%s}"
                       % (k, k, S, k, window(0.4 + k * 0.9, 0.4 + k * 0.9 + 0.8, S, 0.2)))
            x += w
            if k < len(states) - 1:
                body.append(licon("chevron-right", x + 3, sy + 4, 12, p["subtle"]))
                x += 18
        assert x <= W - PAD, x
        H = sy + 20 + PAD
    face, ecss = frame(W, H, 20, p, fill=p["bg"], dur=16)
    return doc(W, H, face + "".join(body), alt, ecss + "".join(css), defs)


def columns(p, mods, alt, cols=3):
    """One tile per Odoo module: its technical name, manifest name and version,
    what it does in one line, then the details."""
    W, PAD, gap = 880, 24, 12
    colw = (W - 2 * PAD - (cols - 1) * gap) / cols
    tw = colw - 36
    laid = []
    for m in mods:
        assert len(m["name"]) * 13.5 * kit.MONO_RATIO <= colw - 76, m["name"]
        assert len(m["meta"]) * 10.5 * kit.MONO_RATIO <= colw - 76, m["meta"]
        laid.append((m, c(p, m["tone"]), wrap(m["summary"], tw, "sans", 14, 500),
                     [wrap(b, tw - 14, "sans", 12.5) for b in m["bullets"]]))
    tiles, y, n = [], PAD, 0
    for row in range(0, len(laid), cols):
        chunk = laid[row:row + cols]
        h = 74 + max(20 * len(s) + 8 + sum(18 * len(b) + 6 for b in bl) for _, _, s, bl in chunk) + 12
        for k, (m, col, summ, bl) in enumerate(chunk):
            x = PAD + k * (colw + gap)
            g = [box(x, y, colw, h, p),
                 '<rect x="%.2f" y="%.2f" width="%.2f" height="3" rx="1.5" fill="%s" fill-opacity=".8"/>'
                 % (x + 18, y, colw - 36, col),
                 icon_box(m["icon"], x + 18, y + 20, col, 32, 17),
                 text(x + 60, y + 34, m["name"], "mono", 13.5, 600, p["fg"]),
                 text(x + 60, y + 50.5, m["meta"], "mono", 10.5, 400, p["subtle"])]
            yy = y + 82
            for line in summ:
                g.append(text(x + 18, yy, line, "sans", 14, 500, p["fg"]))
                yy += 20
            yy += 8
            for b in bl:
                g.append('<circle cx="%.2f" cy="%.2f" r="2.2" fill="%s"/>' % (x + 21, yy - 4.2, col))
                for line in b:
                    g.append(text(x + 32, yy, line, "sans", 12.5, 400, p["muted"]))
                    yy += 18
                yy += 6
            tiles.append('<g class="t" style="animation-delay:%.2fs">%s</g>' % (0.15 + n * 0.1, "".join(g)))
            n += 1
        y += h + gap
    H = int(round(y - gap + PAD))
    face, ecss = frame(W, H, 20, p, fill=p["bg"], dur=16)
    return doc(W, H, face + "".join(tiles), alt, ecss + FADE_CSS)


def save(repo, name, svg):
    out = os.path.join(ODOO, repo, "docs", "readme")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    return len(svg)


def glow(cx, cy, r=125):
    """The header's three coloured glows, taking turns behind the art."""
    return "".join('<circle class="g%d" cx="%d" cy="%d" r="%d" fill="url(#gl%d)"/>' % (k, cx, cy, r, k)
                   for k in (1, 2, 3))


# ── Skybox ─────────────────────────────────────────────────────────────────
def skybox_art(p):
    """A parcel goes under the scanner every three seconds; the receipt counts
    it and the app files it, while the phone's scan line sweeps."""
    d = p["name"] == "dark"
    body_c = "#1E2638" if d else "#E6EAF1"
    screen = "#0B1220" if d else "#FFFFFF"
    card_ink, side, top, tape = ("#C08A52", "#9C6B3B", "#D6A56C", "#E9C998") if d else \
                                ("#C99560", "#A8763F", "#DDB07A", "#F0D3A4")
    defs = ['<linearGradient id="beamg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s" '
            'stop-opacity=".75"/><stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>'
            % (p["primary"], p["primary"]),
            '<linearGradient id="beltf" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset=".14" stop-color="#fff"/><stop offset=".86" stop-color="#fff"/><stop offset="1" '
            'stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="beltm"><rect x="562" y="150" width="172" '
            'height="112" fill="url(#beltf)"/></mask>',
            '<clipPath id="vpc"><rect x="757" y="128" width="86" height="46" rx="6"/></clipPath>']
    g = [glow(700, 172)]
    # the receipt, numbering each parcel as it is scanned
    g.append(box(566, 76, 160, 48, p, 12))
    g.append(text(578, 94, "RECEIPT", "mono", 8.5, 400, p["subtle"]))
    g.append(text(578, 113, "WH/IN/00012", "mono", 12.5, 400, p["fg"]))
    for k in range(3):
        g.append(text(578 + 11 * 12.5 * kit.MONO_RATIO + 8 + k * 19, 113, "-%d" % (k + 1), "mono", 11, 400,
                      p["green"], extra='class="sn%d"' % k))
    # the belt and its parcels
    g.append(box(562, 246, 172, 12, p, 6))
    g.append('<line class="belt" x1="568" y1="246.5" x2="728" y2="246.5" stroke="%s" stroke-opacity=".45" '
             'stroke-width="1.5" stroke-dasharray="6 10"/>' % p["subtle"])
    for x in range(574, 728, 16):
        g.append('<circle cx="%d" cy="252" r="2.6" fill="%s" fill-opacity=".45"/>' % (x, p["subtle"]))
    parcel = ('<path d="M-15 -24 L-9 -30 L21 -30 L15 -24 Z" fill="%s"/><path d="M15 -24 L21 -30 L21 -6 L15 0 Z" '
              'fill="%s"/><rect x="-15" y="-24" width="30" height="24" fill="%s"/>'
              '<path d="M1 -24 L7 -30 L11 -30 L5 -24 Z" fill="%s"/><rect x="1" y="-24" width="4" height="24" fill="%s" '
              'fill-opacity=".8"/><rect x="-12" y="-16" width="11" height="8" rx="1" fill="#F8FAFC"/>'
              % (top, side, card_ink, tape, tape) +
              "".join('<rect x="%.1f" y="-14.5" width="%.1f" height="5" fill="#1F2937"/>' % (-10.5 + o, w_)
                      for o, w_ in ((0, .8), (1.6, .5), (2.8, 1), (4.5, .5), (5.6, .8), (7, .5))))
    g.append('<g mask="url(#beltm)"><g class="pc">%s</g><g class="pc pb">%s</g></g>' % (parcel, parcel))
    # the scanner arch, its beam flashing as each parcel passes
    g.append('<polygon class="beam" points="642,184 670,184 684,245 628,245" fill="url(#beamg)"/>')
    for x in (618, 688):
        g.append(box(x, 172, 7, 74, p, 3))
    g.append(box(612, 166, 89, 14, p, 5))
    g.append('<circle class="blink" cx="656" cy="173" r="2.4" fill="%s"/>' % p["primary"])
    # the phone, filing parcels into a bag
    g.append(box(746, 70, 108, 206, p, 18, body_c))
    g.append('<rect x="751" y="75" width="98" height="196" rx="14" fill="%s"/>' % screen)
    g.append('<rect x="785" y="79" width="30" height="6" rx="3" fill="%s"/>' % body_c)
    g.append(text(758, 88, "9:41", "mono", 6.5, 400, p["fg"]))
    g.append('<rect x="751" y="93" width="98" height="30" fill="%s"/>' % p["primary"])
    g.append(text(759, 107, "Putaway", "sans", 10.5, 700, on(p)))
    g.append(text(759, 117.5, "Bag BAG001 · 3 parcels", "sans", 7, 500, on(p), extra='fill-opacity=".85"'))
    g.append('<rect x="757" y="128" width="86" height="46" rx="6" fill="#0A0F1C"/>')
    bars, x = [], 767.0
    for w_ in (2, 1, 1, 3, 1, 2, 1, 1, 2, 3, 1, 1, 2, 1, 3, 1, 2, 1, 1, 2, 1, 3, 1):
        bars.append('<rect x="%.1f" y="137" width="%d" height="28" fill="#E5E7EB"/>' % (x, w_))
        x += w_ + 1.9
    g.append("".join(bars))
    for (cx_, cy_, sx, sy) in ((760, 131, 1, 1), (840, 131, -1, 1), (760, 171, 1, -1), (840, 171, -1, -1)):
        g.append('<path d="M%d %d v%d M%d %d h%d" stroke="%s" stroke-width="1.6" stroke-linecap="round"/>'
                 % (cx_, cy_ + 7 * sy, -7 * sy, cx_, cy_, 7 * sx, p["primary"]))
    g.append('<g clip-path="url(#vpc)"><rect class="scan" x="759" y="131" width="82" height="1.6" fill="%s"/></g>'
             % c(p, "red"))
    def tag(label, col, y):
        w = width(label, "sans", 6, 600) + 8
        return ('<rect x="%.2f" y="%.1f" width="%.2f" height="8.6" rx="4.3" fill="%s" fill-opacity=".16"/>'
                % (840 - w, y, w, col) + text(844 - w, y + 6.3, label, "sans", 6, 600, col))
    for k, code in enumerate(("SKY-48213-1", "SKY-48213-2", "SKY-48219-1")):
        y = 182 + k * 18
        g.append('<rect x="757" y="%d" width="86" height="15" rx="4" fill="%s" fill-opacity=".05"/>' % (y, p["fg"]))
        g.append(text(762, y + 10.3, code, "mono", 6.6, 400, p["fg"]))
        stored = tag("Stored", p["green"], y + 3.2)
        if k < 2:
            g.append(stored)
        else:
            g.append('<g class="wait">%s</g><g class="done">%s</g>' % (tag("Waiting", p["amber"], y + 3.2), stored))
    g.append('<rect x="757" y="240" width="86" height="17" rx="8.5" fill="%s"/>' % p["primary"])
    g.append(text(800, 251.3, "Scan the location", "sans", 7, 700, on(p), anchor="middle"))
    g.append('<rect x="785" y="264" width="30" height="3" rx="1.5" fill="%s" fill-opacity=".3"/>' % p["fg"])
    # a parcel crosses the beam (x 656) 3.164 s into each 6 s lap; the other one 3 s later
    hit = 6 * (656 - 540) / 220
    css = (".pc{animation:belt 6s linear infinite}.pb{animation-delay:-3s}"
           "@keyframes belt{from{transform:translate(540px,246px)}to{transform:translate(760px,246px)}}"
           ".belt{animation:bm .8s linear infinite}@keyframes bm{to{stroke-dashoffset:-16}}"
           ".beam{animation:beam 3s linear infinite}@keyframes beam{0%%,%s{opacity:.16}%s{opacity:.95}%s,100%%{opacity:.16}}"
           % (pct(hit - 3 - 0.08, 3), pct(hit - 3, 3), pct(hit - 3 + 0.35, 3)) +
           ".scan{animation:scan 2.4s ease-in-out infinite}@keyframes scan{50%{transform:translateY(40px)}}"
           ".blink{animation:blink 1.1s steps(1) infinite}")
    for k in range(3):
        t0 = hit - 3 + 3 * k
        css += ".sn%d{animation:sn%d 9s linear infinite}@keyframes sn%d{%s}" % (k, k, k, window(t0, 8.6, 9, 0.15))
    t0 = hit - 3 + 6
    css += (".done{animation:dn 9s linear infinite}@keyframes dn{%s}" % window(t0, 8.6, 9, 0.15) +
            ".wait{animation:wt 9s linear infinite}@keyframes wt{0%%,%s{opacity:1}%s,%s{opacity:0}%s,100%%{opacity:1}}"
            % (pct(t0 - 0.15, 9), pct(t0, 9), pct(8.6, 9), pct(8.75, 9)))
    return "".join(g), css, "".join(defs)


SKYBOX_FEATURES = [
    ("package-open", "Receiving", "Agents receive parcels into bags from the app. Each opened bag gets an Odoo "
                                  "reference (WH/IN/00012), each parcel a sub-number (-1, -2…).", "primary"),
    ("link-2", "Pre-alert matching", "Receipts are matched to the backoffice's pre-alerts, by button or by an "
                                     "hourly cron. Unmatched ones can become local pre-alerts.", "violet"),
    ("satellite-dish", "Skybox events", "Skybox pushes PARCEL_PROCESSED, PARCEL_UPDATED and more: skybill, weight, "
                                        "size, customer, items. Refused events are retried.", "green"),
    ("archive", "Putaway", "Scan a bag, then store each parcel straight into a location. Parcels missing from the "
                           "bag are refused, and Skybox hears of every move.", "amber"),
    ("list-checks", "Picking", "Preparation orders are batched and dealt in turn to the pickers online, and dealt "
                               "again if a picker logs out.", "pink"),
    ("package", "Carton packing", "Carton, then bags, then parcels. Each scan creates the Express shipment and "
                                  "prints its label; the carton weighs itself.", "primary"),
    ("truck", "Shipping", "Cartons and trackings go to the backoffice. Orders move to Ready to ship, then Shipped, "
                          "then Past orders.", "violet"),
    ("printer", "Silent printing", "A small Python agent on the packing PC prints the labels without a dialog, "
                                   "and an alert goes up if it stops.", "green"),
    ("users", "Roles and languages", "Packer, Picker, Agent, Manager and Admin are checkboxes that combine. Screens "
                                     "follow each user's language.", "amber"),
]
SKYBOX_STEPS = [
    dict(icon="package-open", title="Receiving", who="Agent", tone="primary",
         how="/bag/open → /receive ×N → /bag/close", result="Parcels received under a WH/IN reference"),
    dict(icon="link-2", title="Matching", who="Office", tone="violet",
         how="Match Pre-alerts, or the hourly cron", result="Matched, or Not found"),
    dict(icon="satellite-dish", title="Processing", who="Skybox", tone="green",
         how="POST /skybox/events", result="Parcel Processed: skybill and measures"),
    dict(icon="archive", title="Putaway", who="Agent", tone="primary",
         how="/putaway (the bag) → /store (parcel + location)", result="Parcel Stored, STORED movement sent"),
    dict(icon="clipboard-list", title="Order", who="Skybox", tone="green",
         how="Preparation order → batch → next picker", result="Order New"),
    dict(icon="list-checks", title="Picking", who="Picker", tone="pink",
         how="/orders → /order/scan ×N", result="Order Picked"),
    dict(icon="package", title="Packing", who="Packer", tone="amber",
         how="/carton/new → bag → scan ×N → /carton/close", result="Express labels printed, Ready to ship"),
    dict(icon="truck", title="Shipping", who="Office", tone="violet",
         how="Carrier and tracking number", result="Shipped, then Past orders"),
]
SKYBOX_STATES = [("New", "subtle"), ("Picking", "violet"), ("Picked", "violet"), ("Packed", "amber"),
                 ("Ready to ship", "primary"), ("Shipped", "green"), ("Past orders", "subtle")]


def stock_board(p):
    """The live stock board in small: totals by age, then each location with
    its parcels by age; parcels that just moved get a ring."""
    W, PAD = 880, 24
    kpis = [("Parcels in stock", "248", "fg"), ("Recent, under 7 days", "172", "green"),
            ("To watch, 7 days +", "61", "amber"), ("Old, 30 days +", "15", "red"), ("Oldest parcel", "42 days", "red")]
    kw = (W - 2 * PAD - 4 * 10) / 5
    g, css = [], [FADE_CSS]
    for k, (label, value, key) in enumerate(kpis):
        x = PAD + k * (kw + 10)
        col = p["fg"] if key == "fg" else c(p, key)
        g.append('<g class="t" style="animation-delay:%.2fs">' % (0.1 + k * 0.06) + box(x, PAD, kw, 64, p, 12) +
                 '<rect x="%.2f" y="%d" width="3" height="40" rx="1.5" fill="%s"/>' % (x + 12, PAD + 12, col) +
                 text(x + 24, PAD + 27, label, "sans", 11.5, 400, p["muted"]) +
                 text(x + 24, PAD + 52, value, "sans", 21, 600, col) + "</g>")
    rows = {"A": [(9, 1, 0, 0), (5, 2, 0, 0), (7, 2, 1, 0), (3, 4, 2, 4), (12, 3, 0, 0), (6, 1, 2, 2)],
            "B": [(2, 1, 0, 0), (10, 6, 3, 3), (4, 3, 1, 0), (14, 2, 1, 0), (8, 6, 6, 2), (11, 6, 3, 0)],
            "C": [(8, 3, 0, 0), (4, 1, 1, 0), (11, 4, 2, 1), (6, 2, 1, 0), (9, 4, 3, 0), (5, 1, 0, 0)]}
    moved = {("A", 3): 0, ("B", 3): 3, ("C", 2): 6}
    tw = (W - 2 * PAD - 5 * 10) / 6
    y = PAD + 64 + 22
    n = 0
    for zone, tiles in rows.items():
        g.append(text(PAD, y + 9, "ROW %s" % zone, "mono", 10.5, 400, p["subtle"], ls=.8))
        y += 18
        for k, (rec, watch, old, alert) in enumerate(tiles):
            x = PAD + k * (tw + 10)
            tot = rec + watch + old
            bw = tw - 24
            t = ['<g class="t" style="animation-delay:%.2fs">' % (0.3 + n * 0.035), box(x, y, tw, 52, p, 10),
                 text(x + 12, y + 20, "%s-%02d" % (zone, k + 1), "mono", 11.5, 400, p["fg"]),
                 text(x + tw - 12, y + 20, "%d parcels" % tot, "sans", 11, 400, p["muted"], anchor="end"),
                 '<rect x="%.2f" y="%d" width="%.2f" height="6" rx="3" fill="%s" fill-opacity=".08"/>'
                 % (x + 12, y + 32, bw, p["fg"])]
            seg, sx = [], x + 12
            for val, key in ((rec, "green"), (watch, "amber"), (old, "red")):
                if val:
                    w_ = bw * val / tot
                    seg.append('<rect x="%.2f" y="%d" width="%.2f" height="6" fill="%s"/>' % (sx, y + 32, w_, c(p, key)))
                    sx += w_
            t.append('<g class="bar" style="animation-delay:%.2fs"><clipPath id="bc%d"><rect x="%.2f" y="%d" '
                     'width="%.2f" height="6" rx="3"/></clipPath><g clip-path="url(#bc%d)">%s</g></g>'
                     % (0.5 + n * 0.035, n, x + 12, y + 32, bw, n, "".join(seg)))
            if alert:
                t.append('<circle class="al" cx="%.2f" cy="%d" r="8.5" fill="%s"/>' % (x + tw - 3, y + 3, c(p, "red")) +
                         '<circle cx="%.2f" cy="%d" r="8.5" fill="%s"/>' % (x + tw - 3, y + 3, c(p, "red")) +
                         text(x + tw - 3, y + 6.4, str(alert), "sans", 9.5, 700, "#FFFFFF", anchor="middle"))
            t.append("</g>")
            if (zone, k) in moved:
                t.append('<rect class="mv" style="animation-delay:%ds" x="%.2f" y="%d" width="%.2f" height="52" rx="10" '
                         'fill="none" stroke="%s" stroke-width="1.75"/>' % (moved[(zone, k)], x, y, tw, p["primary"]))
            g.append("".join(t))
            n += 1
        y += 52 + 16
    # legend
    y += 2
    x = PAD
    for label, key in (("Recent", "green"), ("To watch", "amber"), ("Old", "red")):
        g.append('<circle cx="%.2f" cy="%.2f" r="4" fill="%s"/>' % (x + 4, y + 5, c(p, key)))
        g.append(text(x + 14, y + 9, label, "sans", 12, 400, p["muted"]))
        x += 14 + width(label, "sans", 12) + 22
    g.append('<rect x="%.2f" y="%.2f" width="18" height="12" rx="3" fill="none" stroke="%s" stroke-width="1.6"/>'
             % (x, y - 1, p["primary"]))
    g.append(text(x + 26, y + 9, "Moved since the last refresh", "sans", 12, 400, p["muted"]))
    x += 26 + width("Moved since the last refresh", "sans", 12) + 22
    g.append('<circle cx="%.2f" cy="%.2f" r="6.5" fill="%s"/>' % (x + 6.5, y + 5, c(p, "red")) +
             text(x + 6.5, y + 8.3, "3", "sans", 8.5, 700, "#FFFFFF", anchor="middle"))
    g.append(text(x + 20, y + 9, "Old parcels in the zone", "sans", 12, 400, p["muted"]))
    H = int(y + 14 + PAD)
    face, ecss = frame(W, H, 20, p, fill=p["bg"], dur=15)
    css.append(".bar{transform-box:fill-box;transform-origin:left center;animation:bar 1s cubic-bezier(.22,1,.36,1) "
               "backwards}@keyframes bar{from{transform:scaleX(0)}}"
               ".mv{opacity:0;animation:mv 9s ease-in-out infinite}@keyframes mv{0%,100%{opacity:0}4%,22%{opacity:1}30%{opacity:0}}"
               ".al{transform-box:fill-box;transform-origin:center;animation:ping 2.6s cubic-bezier(0,0,.2,1) infinite}"
               "@keyframes ping{0%{transform:scale(1);opacity:.6}80%,100%{transform:scale(2.2);opacity:0}}")
    alt = ("The live stock board: 248 parcels in stock, 172 recent (under 7 days), 61 to watch (7 days and more), "
           "15 old (30 days and more), the oldest at 42 days. Rows A, B and C of locations, each with its parcel count "
           "split by age, a ring on parcels moved since the last refresh, and a red badge on zones with old parcels.")
    return doc(W, H, face + "".join(g), alt, ecss + "".join(css))


def skybox_architecture(p):
    """Odoo in the middle; the app and the print agent on the left, Skybox, the
    backoffice and Express on the right. Dots carry the calls."""
    W, PAD = 880, 24
    LW, CX, CW = 196, 296, 288
    RX = W - PAD - LW
    g, css, n = [], [FADE_CSS], 0

    def side(x, y, h, icon, ttl, lines, key):
        nonlocal n
        col = c(p, key)
        s = [box(x, y, LW, h, p, 12), icon_box(icon, x + 14, y + 14, col, 28, 15),
             text(x + 52, y + 33, ttl, "sans", 13.5, 600, p["fg"])]
        for j, line in enumerate(lines):
            assert width(line, "sans", 11.5) <= LW - 28, line
            s.append(text(x + 14, y + 60 + 16 * j, line, "sans", 11.5, 400, p["muted"]))
        g.append('<g class="t" style="animation-delay:%.2fs">%s</g>' % (0.2 + n * 0.08, "".join(s)))
        n += 1
        return y + h / 2

    items = [("smartphone", "controllers/picker_api.py", "/skybox/api/* · the mobile API"),
             ("radio-tower", "controllers/skybox_events.py", "/skybox/events · /skybox/ping"),
             ("printer", "controllers/print_agent.py", "/skybox/print/jobs"),
             ("database", "models/", "receipts, parcels, orders, cartons"),
             ("layout-grid", "static/  (OWL)", "the live stock board"),
             ("timer", "crons", "matching, redistribution, push, alerts")]
    ch = 44 + len(items) * 40 + 8
    cy0 = PAD
    oc = kit.icon_color(ODOO_C, p)
    center = [box(CX, cy0, CW, ch, p, 14),
              '<path d="M%d %d V%d Q%d %d %d %d H%d Q%d %d %d %d V%d Z" fill="%s" fill-opacity=".14"/>'
              % (CX + .5, cy0 + 40, cy0 + 14, CX + .5, cy0 + .5, CX + 14, cy0 + .5, CX + CW - 14, CX + CW - .5,
                 cy0 + .5, CX + CW - .5, cy0 + 14, cy0 + 40, oc),
              '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>' % (CX, cy0 + 40, CX + CW, cy0 + 40, p["border"]),
              bicon("SiOdoo", CX + 14, cy0 + 7, 26, oc),
              text(CX + 48, cy0 + 25.5, "Odoo 18 · skybox_custom", "sans", 13.5, 600, p["fg"])]
    for k, (icon, path, desc) in enumerate(items):
        y = cy0 + 44 + k * 40
        center.append(licon(icon, CX + 16, y + 6, 14, p["primary"]))
        center.append(text(CX + 40, y + 16, path, "mono", 10.5, 400, p["fg"]))
        assert width(desc, "sans", 11.5) <= CW - 56, desc
        center.append(text(CX + 40, y + 32, desc, "sans", 11.5, 400, p["muted"]))
    g.append('<g class="t" style="animation-delay:.1s">%s</g>' % "".join(center))
    ym = side(PAD, PAD, 104, "smartphone", "Mobile app", ["Agent · Picker · Packer", "Scans, putaway, picking,",
                                                          "packing"], "primary")
    ya = side(PAD, PAD + 122, 88, "printer", "Print agent", ["Python 3.8+, no packages", "Windows · Linux · macOS"],
              "green")
    yp = side(PAD, PAD + 122 + 88 + 30, 72, "scan-barcode", "Label printer", ["A Zebra ZD420, for example"], "amber")
    ys = side(RX, PAD, 88, "satellite-dish", "Skybox platform", ["Parcel events, preparation", "orders, movements"],
              "violet")
    yb = side(RX, PAD + 100, 88, "building-2", "Backoffice", ["Pre-alerts for matching;", "trackings and cartons"],
              "pink")
    ye = side(RX, PAD + 200, 88, "truck", "Express API", ["Creates the shipments and", "their PDF labels"], "amber")
    links = [(PAD + LW, ym, CX, ym, "JSON-RPC", 1, 0.0), (PAD + LW, ya, CX, ya, "jobs", -1, 0.7),
             (RX, ys, CX + CW, ys, "events", 1, 0.3), (CX + CW, yb, RX, yb, "HTTP", 1, 1.1),
             (CX + CW, ye, RX, ye, "labels", 1, 1.6), (PAD + LW / 2, PAD + 122 + 88, PAD + LW / 2, yp - 36, "", 1, 0.4)]
    defs = ('<radialGradient id="lg"><stop offset="0" stop-color="%s" stop-opacity=".7"/><stop offset="1" '
            'stop-color="%s" stop-opacity="0"/></radialGradient>' % (p["primary"], p["primary"]))
    wires = []
    for x1, y1, x2, y2, label, direction, delay in links:
        if direction < 0:
            x1, y1, x2, y2 = x2, y2, x1, y1
        path = "M%.1f %.1f L%.1f %.1f" % (x1, y1, x2, y2)
        wires.append('<path d="%s" stroke="%s" stroke-opacity=".5" stroke-width="1.5" stroke-dasharray="3 5"/>'
                     % (path, p["primary"]))
        for r_, fill in ((9, "url(#lg)"), (3, p["primary"])):
            wires.append('<circle r="%d" fill="%s" opacity="0"><animateMotion dur="2.2s" begin="%.1fs" '
                         'repeatCount="indefinite" path="%s"/><animate attributeName="opacity" values="0;1;1;0" '
                         'keyTimes="0;.15;.85;1" dur="2.2s" begin="%.1fs" repeatCount="indefinite"/></circle>'
                         % (r_, fill, delay, path, delay))
        if label:
            mx = (x1 + x2) / 2
            wires.append(text(mx, min(y1, y2) - 7, label, "mono", 9.5, 400, p["subtle"], anchor="middle"))
    bottom = max(cy0 + ch, PAD + 122 + 88 + 30 + 72, PAD + 200 + 88)
    H = bottom + 46
    g.append(text(W / 2, H - 20, "Depends on stock, hr and mail · API keys by type: Login, My API, External API",
                  "mono", 10, 400, p["subtle"], anchor="middle"))
    face, ecss = frame(W, H, 20, p, fill=p["bg"], dur=15)
    alt = ("Architecture: Odoo 18 and the skybox_custom module in the middle, with the mobile API, the Skybox event "
           "endpoints, the print agent's job endpoint, the models, the OWL stock board and the crons. On the left, the "
           "mobile app (JSON-RPC) and the print agent, which drives the label printer. On the right, the Skybox platform "
           "sends events; Odoo calls the backoffice over HTTP and the Express API for labels.")
    return doc(W, H, face + "".join(wires) + "".join(g), alt, ecss + "".join(css), defs)


# ── HR Management ──────────────────────────────────────────────────────────
def hr_art(p):
    """A time clock reads a fingerprint; the day's attendance fills in."""
    d = p["name"] == "dark"
    body_c = "#1E2638" if d else "#E6EAF1"
    defs = ['<clipPath id="padc"><rect x="608" y="172" width="52" height="52" rx="12"/></clipPath>']
    g = [glow(712, 176)]
    g.append(box(574, 80, 120, 186, p, 18, body_c))
    g.append('<rect x="586" y="92" width="96" height="68" rx="8" fill="#0A0F1C"/>')
    g.append(text(634, 125, "08:57", "mono", 22, 400, "#20D3EE", anchor="middle"))
    g.append(text(634, 140, "MON 07 DEC", "mono", 7.5, 400, "#94A3B8", anchor="middle"))
    g.append(text(634, 152, "IN · BADGE 1042", "mono", 7, 400, "#4BC389", anchor="middle", extra='class="blink2"'))
    g.append(box(606, 170, 56, 56, p, 14, p["bg"]))
    g.append(licon("fingerprint", 617, 181, 34, p["primary"], 1.6))
    g.append('<g clip-path="url(#padc)"><rect class="fp" x="608" y="172" width="52" height="9" fill="%s" '
             'fill-opacity=".28"/></g>' % p["primary"])
    g.append('<circle class="blink" cx="614" cy="246" r="2.6" fill="%s"/>' % p["green"])
    g.append('<circle cx="625" cy="246" r="2.6" fill="%s" fill-opacity=".4"/>' % p["subtle"])
    for k in range(3):
        g.append('<rect x="642" y="%.1f" width="14" height="1.6" rx=".8" fill="%s" fill-opacity=".35"/>'
                 % (241.6 + k * 3.4, p["subtle"]))
    # punches travel to the list
    path = "M696 172 L714 172"
    g.append('<path d="%s" stroke="%s" stroke-opacity=".55" stroke-width="1.5" stroke-dasharray="2 4"/>'
             % (path, p["primary"]))
    for k in range(2):
        g.append('<circle r="2.6" fill="%s"><animateMotion dur="1.2s" begin="%.1fs" repeatCount="indefinite" '
                 'path="%s"/></circle>' % (p["primary"], k * 0.6, path))
    g.append(box(716, 72, 140, 206, p, 14))
    g.append(text(728, 93, "Attendance", "sans", 10.5, 600, p["fg"]))
    g.append(text(844, 93, "TODAY", "mono", 7, 400, p["subtle"], anchor="end"))
    g.append('<line x1="716" y1="102" x2="856" y2="102" stroke="%s"/>' % p["border"])
    people = [("AB", "08:57", "On time", "green"), ("SK", "09:34", "Late", "amber"), ("MR", "—", "On leave", "blue"),
              ("YL", "08:49", "On time", "green"), ("HN", "14:27", "Break late", "pink")]
    css = []
    T = 10.0
    for k, (ini, tm, st, key) in enumerate(people):
        y = 110 + k * 33
        col = c(p, key)
        pl, _ = pill(846, y + 4, st, col, 6.8, 13, "end")
        g.append('<g class="pr%d"><circle cx="738" cy="%d" r="9.5" fill="%s" fill-opacity=".16" stroke="%s" '
                 'stroke-opacity=".5"/>' % (k, y + 11, col, col) +
                 text(738, y + 13.6, ini, "sans", 7.5, 700, col, anchor="middle") +
                 '<rect x="753" y="%d" width="34" height="4" rx="2" fill="%s" fill-opacity=".35"/>' % (y + 5, p["fg"]) +
                 text(753, y + 19.5, tm, "mono", 7.5, 400, p["muted"]) + pl + "</g>")
        t0 = 0.6 + k * 1.2
        css.append(".pr%d{animation:pr%d %.1fs cubic-bezier(.22,1,.36,1) infinite}@keyframes pr%d{0%%,%s{opacity:0;"
                   "transform:translateX(8px)}%s,%s{opacity:1;transform:none}%s,100%%{opacity:0;transform:none}}"
                   % (k, k, T, k, pct(t0, T), pct(t0 + 0.5, T), pct(9.2, T), pct(9.6, T)))
    css.append(".fp{animation:fp 2.2s ease-in-out infinite}@keyframes fp{50%{transform:translateY(43px)}}"
               ".blink{animation:blink 1.1s steps(1) infinite}.blink2{animation:blink 2.2s steps(1) infinite}")
    return "".join(g), "".join(css), "".join(defs)


HR_MODULES = [
    dict(icon="id-card", name="employee", meta="Employee_custom · 18.0.1.0.0", tone="primary",
         summary="Enriches the employee record.",
         bullets=["Time-clock badge, hire date, and a type: worker, employee or executive",
                  "Department types: head office, branch, warehouse, airport",
                  "Day or night shift, suggested from the department",
                  "Leave balance: +1.5 days a month, a seniority bonus every 5 years",
                  "Probation periods 1 and 2, with email alerts and a note in the chatter",
                  "The balance can only be edited by administrators"]),
    dict(icon="calendar-days", name="holiday", meta="HR New Time Off · 1.0", tone="violet",
         summary="Rebuilds time off.",
         bullets=["Requests by full range, half day or hours",
                  "Paid, unpaid, sick and other leave",
                  "Maternity, marriage and bereavement leave, with tracked quotas",
                  "Unconfirmed, then manager, then HR; requests for someone else, with a substitute",
                  "Moroccan public holidays, and a warning when one falls in a request",
                  "Balance expiry alerts: a 2-year cycle, 90 days ahead",
                  "A Total leave balance wizard"]),
    dict(icon="fingerprint", name="attendance_devices", meta="Attendance Devices · 1.2", tone="green",
         summary="Connects the time clocks to hr.attendance.",
         bullets=["Networked ZKTeco clocks through pyzk, read in parallel",
                  "Raw punches kept, with a sync log",
                  "Shifts: hours, break, Saturday, night threshold",
                  "Breaks, net hours and statuses computed for you",
                  "Absences generated; validated leave taken into account",
                  "Clock drift checked on every device",
                  "An overview, with filters by date and department"]),
]
HR_STEPS = [
    dict(icon="fingerprint", title="Badge", who="Time clock", tone="primary",
         how="In, break, out", result="A punch on the ZKTeco device"),
    dict(icon="refresh-cw", title="Sync", who="Every 10 min", tone="violet",
         how="Read through pyzk, clock drift checked", result="Raw punches and a sync log"),
    dict(icon="eraser", title="Clean-up", who="Odoo", tone="green",
         how="Double badges under 60 s merged", result="One punch per event, in pairs"),
    dict(icon="calculator", title="Compute", who="Odoo", tone="amber",
         how="Shift day, breaks, net hours", result="An attendance per shift day"),
    dict(icon="tags", title="Statuses", who="Odoo", tone="pink",
         how="Late, absence, leave, anomaly", result="Statuses added, never erased"),
    dict(icon="badge-check", title="HR review", who="HR", tone="primary",
         how="A Resolved reason, from a fixed list", result="Locked before payroll"),
]
HR_STATUSES = [("On time", "Compliant", "green"), ("Late", "Start + 30 min", "amber"),
               ("Late from break", "Break over 1 h 15", "amber"), ("Morning absence", "Start + 2 h 30", "red"),
               ("Afternoon absence", "No return within 2 h", "red"), ("Absent", "No punch at all", "red"),
               ("On leave", "Validated time off", "blue"), ("Missing checkout", "Exit not badged", "violet"),
               ("Anomaly", "Unusable punches", "subtle"), ("Resolved", "Handled by HR", "primary")]


def statuses(p, items, alt, cols=5):
    W, PAD, gap, h = 880, 24, 8, 64
    tw = (W - 2 * PAD - (cols - 1) * gap) / cols
    g, css = [], [FADE_CSS]
    for i, (label, rule, key) in enumerate(items):
        r_, k = divmod(i, cols)
        x, y = PAD + k * (tw + gap), PAD + r_ * (h + gap)
        col = c(p, key)
        assert width(label, "sans", 13, 600) <= tw - 38, label
        g.append('<g class="t" style="animation-delay:%.2fs">' % (0.1 + i * 0.06) +
                 '<rect x="%.2f" y="%d" width="%.2f" height="%d" rx="12" fill="%s" fill-opacity=".07" stroke="%s" '
                 'stroke-opacity=".38"/>' % (x, y, tw, h, col, col) +
                 '<circle cx="%.2f" cy="%d" r="4" fill="%s"/>' % (x + 18, y + 22, col) +
                 text(x + 30, y + 26.5, label, "sans", 13, 600, col) +
                 text(x + 15, y + 48, rule, "sans", 11.5, 400, p["muted"]) +
                 '<rect class="st" style="animation-delay:%.1fs" x="%.2f" y="%d" width="%.2f" height="%d" rx="12" '
                 'fill="none" stroke="%s" stroke-width="1.75"/></g>' % (1 + i * 0.9, x, y, tw, h, col))
    rows = -(-len(items) // cols)
    H = PAD + rows * h + (rows - 1) * gap + PAD
    face, ecss = frame(W, H, 20, p, fill=p["bg"], dur=14)
    css.append(".st{opacity:0;animation:st %.1fs ease-in-out infinite}@keyframes st{0%%,100%%{opacity:0}2%%,6%%{opacity:1}"
               "10%%{opacity:0}}" % (len(items) * 0.9 + 1.5))
    return doc(W, H, face + "".join(g), alt, ecss + "".join(css))


# ── App Articles ───────────────────────────────────────────────────────────
def articles_art(p):
    """Spreadsheet rows are read one by one and come out as products, in batches."""
    g = [glow(712, 170)]
    g.append(box(566, 78, 138, 190, p, 12))
    g.append(licon("sheet", 576, 86, 12, p["green"]))
    g.append(text(593, 95.5, "articles.xlsx", "mono", 8, 400, p["fg"]))
    g.append('<line x1="566" y1="104" x2="704" y2="104" stroke="%s"/>' % p["border"])
    cols_x = (588, 620, 652, 684)
    for k, ch in enumerate("ABCD"):
        g.append(text(cols_x[k] + 12, 115, ch, "mono", 7, 400, p["subtle"], anchor="middle"))
    widths = [(22, 18, 24, 12), (16, 24, 14, 16), (24, 12, 20, 10), (18, 20, 24, 14), (12, 22, 16, 16),
              (20, 16, 22, 12), (24, 14, 18, 10), (14, 24, 12, 16)]
    g.append('<rect class="band" x="567" y="120" width="136" height="17" fill="%s" fill-opacity=".16"/>' % p["primary"])
    for r, ws in enumerate(widths):
        y = 120 + r * 17
        g.append(text(576, y + 11, str(r + 1), "mono", 7, 400, p["subtle"], anchor="middle"))
        for k, w_ in enumerate(ws):
            g.append('<rect x="%d" y="%d" width="%d" height="4" rx="2" fill="%s" fill-opacity=".28"/>'
                     % (cols_x[k] + 3, y + 6.5, w_, p["fg"]))
    path = "M707 168 L719 168"
    for k in range(2):
        g.append('<circle r="2.4" fill="%s"><animateMotion dur="1s" begin="%.1fs" repeatCount="indefinite" '
                 'path="%s"/></circle>' % (p["primary"], k * 0.5, path))
    for k, op in ((2, ".35"), (1, ".6")):
        g.append(box(722 + 4 * k, 80 - 5 * k, 134 - 8 * k, 152, p, 12, extra='opacity="%s"' % op))
    front = [box(722, 80, 134, 152, p, 12),
             '<rect x="730" y="88" width="118" height="62" rx="8" fill="%s" fill-opacity=".12"/>' % p["violet"],
             licon("shirt", 772, 102, 34, p["violet"], 1.6),
             text(731, 166, "Linen shirt", "sans", 10.5, 600, p["fg"]),
             text(731, 179, "HS 6205 · Portugal", "mono", 7, 400, p["subtle"]),
             text(731, 197, "249.00 MAD", "sans", 11.5, 700, p["primary"])]
    for k, s in enumerate("SML"):
        front.append('<rect x="%d" y="205" width="15" height="13" rx="3" fill="none" stroke="%s"/>'
                     % (731 + k * 18, p["border"]) + text(738.5 + k * 18, 214.5, s, "mono", 7, 400, p["muted"],
                                                          anchor="middle"))
    for k, col in enumerate(("#1E3A8A", "#F5F5F4", "#B45309")):
        front.append('<circle cx="%d" cy="211.5" r="4.5" fill="%s" stroke="%s"/>' % (800 + k * 13, col, p["border"]))
    g.append('<g class="deal">%s</g>' % "".join(front))
    g.append(text(722, 251, "queue_job · batches of 30", "mono", 7.5, 400, p["subtle"]))
    g.append('<rect x="722" y="257" width="134" height="6" rx="3" fill="%s" fill-opacity=".1"/>' % p["fg"])
    g.append('<rect class="prog" x="722" y="257" width="134" height="6" rx="3" fill="%s"/>' % p["primary"])
    css = (".band{animation:band 12s steps(8,end) infinite}@keyframes band{to{transform:translateY(136px)}}"
           ".prog{transform-box:fill-box;transform-origin:left center;animation:prog 12s steps(8,end) infinite}"
           "@keyframes prog{from{transform:scaleX(.125)}to{transform:scaleX(1.125)}}"
           ".deal{animation:deal 1.5s cubic-bezier(.22,1,.36,1) infinite}"
           "@keyframes deal{0%{transform:translateY(-4px);opacity:.55}35%,100%{transform:none;opacity:1}}")
    return "".join(g), css, ""


ARTICLES_FEATURES = [
    ("shirt", "Articles to products", "Rows become product templates with size and colour variants, brand, HS code, "
                                      "origin, composition, both prices and the right tax.", "primary"),
    ("folder-tree", "A category tree", "Up to six levels, from brand and gender down. Income and expense accounts "
                                       "and journals are created when missing.", "violet"),
    ("receipt", "Supplier invoices", "Invoice lines become purchase orders per supplier and import file, for the "
                                     "destination warehouse.", "green"),
    ("badge-percent", "Event price lists", "Dated price lists per price group, with a minimum quantity: Black "
                                           "Friday and every other sale.", "amber"),
    ("arrow-left-right", "Stock transfers", "Internal transfers between locations, confirmed and validated in "
                                            "one go.", "pink"),
    ("layers", "Batches in a queue", "Imports run as queue_job batches of 30 to 50 records, so a large file never "
                                     "freezes the screen.", "primary"),
    ("bell", "Live progress", "Every batch is counted, and one notification gives the result. It still arrives if "
                              "a batch rolls back.", "violet"),
    ("shield-check", "Duplicate guard", "Barcodes already in Odoo are listed before anything is created; skip them "
                                        "or go on.", "green"),
    ("image", "Images from links", "Product pictures are fetched from the links in the file and stored on the "
                                   "product.", "amber"),
]
ARTICLES_STEPS = [
    dict(icon="sheet", title="Load", who="Office", tone="primary",
         how="Odoo's import, into app.article and the others", result="Rows in a staging table"),
    dict(icon="list-checks", title="Select", who="Office", tone="violet",
         how="Pick the rows, run the import action", result="Rows already imported are skipped"),
    dict(icon="shield-check", title="Check", who="Odoo", tone="green",
         how="Barcodes looked up in Odoo first", result="Duplicates listed before anything"),
    dict(icon="layers", title="Queue", who="queue_job", tone="amber",
         how="Batches of 30 to 50, one tracker", result="Jobs run in the background"),
    dict(icon="boxes", title="Create", who="Odoo", tone="pink",
         how="Products, categories, purchase orders, price lists, transfers", result="Real Odoo records"),
    dict(icon="bell", title="Report", who="Odoo bus", tone="primary",
         how="One message for the whole import", result="Success, or the rows to fix"),
]


# ── Optifuel ───────────────────────────────────────────────────────────────
def optifuel_art(p):
    """A truck loads at the depot, then empties one compartment at each stop
    of its round."""
    d = p["name"] == "dark"
    defs = []
    g = [glow(720, 176)]
    g.append(box(562, 68, 294, 214, p, 14, mix(p["bg"], p["card"], .55) if d else "#F2F5F9"))
    for dd in ("M562 200 C 640 190, 700 120, 856 112", "M650 68 C 660 140, 700 220, 690 282",
               "M562 120 C 640 140, 760 190, 856 236"):
        g.append('<path d="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="7" stroke-linecap="round"/>'
                 % (dd, p["fg"], ".05" if d else ".06"))
    depot = (610, 238)
    stops = [(672, 178), (760, 150), (820, 208), (744, 252)]
    route = [depot] + stops + [depot]
    arrive, T, kt, kp = polyline_timing(route, 72.0, 0.9, 0.4, first_dwell=1.6)
    d_ = "M" + " L".join("%d %d" % q for q in route)
    g.append('<path d="%s" fill="none" stroke="%s" stroke-opacity=".6" stroke-width="2" stroke-dasharray="1 6" '
             'stroke-linecap="round" stroke-linejoin="round"/>' % (d_, p["primary"]))
    g.append(box(depot[0] - 12, depot[1] - 12, 24, 24, p, 7, p["bg"]))
    g.append(licon("warehouse", depot[0] - 7, depot[1] - 7, 14, p["primary"]))
    g.append(text(depot[0], depot[1] + 23, "DEPOT", "mono", 7.5, 400, p["subtle"], anchor="middle"))
    css = []
    for k, (x, y) in enumerate(stops):
        g.append('<circle cx="%d" cy="%d" r="11" fill="%s" stroke="%s"/>' % (x, y, p["bg"], p["border"]))
        g.append(licon("fuel", x - 5.5, y - 5.5, 11, p["muted"]))
        g.append('<circle class="hit%d" cx="%d" cy="%d" r="11" fill="%s" fill-opacity=".14" stroke="%s" '
                 'stroke-width="1.6"/>' % (k, x, y, p["green"], p["green"]))
        a = arrive[k + 1]
        css.append(".hit%d{opacity:0;animation:hit%d %.2fs linear infinite}@keyframes hit%d{%s}"
                   % (k, k, T, k, window(a, a + 0.9, T, 0.25)))
    g.append('<g><animateMotion dur="%.2fs" repeatCount="indefinite" calcMode="linear" keyTimes="%s" keyPoints="%s" '
             'path="%s"/><circle r="11.5" fill="%s"/>%s</g>'
             % (T, kt, kp, d_, p["primary"], licon("truck", -6.5, -6.5, 13, on(p))))
    # the truck's compartments: filled at the depot, emptied one per stop
    g.append(box(574, 80, 146, 66, p, 10))
    g.append(text(584, 97, "Truck 48213-A", "sans", 9.5, 600, p["fg"]))
    g.append(text(710, 97, "4 x 9 m³", "mono", 7, 400, p["subtle"], anchor="end"))
    fuels = [("amber", "Diesel"), ("green", "Unleaded"), ("amber", "Diesel"), ("green", "Unleaded")]
    for k, (key, _) in enumerate(fuels):
        x = 584 + k * 32
        defs.append('<clipPath id="cc%d"><rect x="%d" y="104" width="28" height="22" rx="4"/></clipPath>' % (k, x))
        g.append('<rect x="%d" y="104" width="28" height="22" rx="4" fill="%s" fill-opacity=".05" stroke="%s"/>'
                 % (x, p["fg"], p["border"]))
        g.append('<g clip-path="url(#cc%d)"><rect class="lv%d" x="%d" y="104" width="28" height="22" fill="%s" '
                 'fill-opacity=".85"/></g>' % (k, k, x, c(p, key)))
        a = arrive[k + 1]
        css.append(".lv%d{transform-box:fill-box;transform-origin:center bottom;animation:lv%d %.2fs linear infinite}"
                   "@keyframes lv%d{0%%{transform:scaleY(0)}%s,%s{transform:scaleY(1)}%s,100%%{transform:scaleY(0)}}"
                   % (k, k, T, k, pct(1.4, T), pct(a + 0.05, T), pct(a + 0.8, T)))
    for k, (key, label) in enumerate(fuels[:2]):
        x = 584 + k * 52
        g.append('<circle cx="%d" cy="135.5" r="2.6" fill="%s"/>' % (x + 3, c(p, key)))
        g.append(text(x + 10, 138, label, "mono", 7, 400, p["muted"]))
    return "".join(g), "".join(css), "".join(defs)


OPTIFUEL_MODULES = [
    dict(icon="globe", name="portal_service_order", meta="Service Order Portal · 0.1", tone="primary",
         summary="Customers order online.",
         bullets=["A portal form for orders: products, quantities, preferred date",
                  "Each order carries the customer's delivery constraints",
                  "Linked to its sale order once confirmed"]),
    dict(icon="receipt", name="sales", meta="Optifuel System sales", tone="violet",
         summary="Orders that know how they ship.",
         bullets=["Logistic flags from the customer: solo, private, pump, load flexibility",
                  "Large-truck access and own-fleet customers",
                  "The customer's GPS position, carried to the order"]),
    dict(icon="map-pin", name="contact", meta="Contact System · 0.1", tone="green",
         summary="Customers as delivery points.",
         bullets=["Latitude and longitude",
                  "Maximum and critical stock, with the current stock computed",
                  "Transport type and delivery preferences"]),
    dict(icon="truck", name="fleet_management", meta="FleetManagement · 0.1", tone="amber",
         summary="Trucks and their compartments.",
         bullets=["Compartments with their capacity in m³",
                  "Available, selected, unavailable or in repair",
                  "Weekly mileage reset by a cron; trucks over the limit are blocked",
                  "A kanban by status, compartments drawn on each card"]),
    dict(icon="route", name="logistique", meta="Awka Logistique · 1.0", tone="pink",
         summary="Plans the day.",
         bullets=["Exports orders, trucks and depots as JSON, kept in a history",
                  "Road distances from GraphHopper, cached in a distance matrix",
                  "Assigns orders to trucks with a MILP (PuLP and CBC)",
                  "Creates the trips and deliveries, compartment by compartment"]),
    dict(icon="container", name="stock_livraison", meta="Optifuel System", tone="primary",
         summary="Trips, loaded and delivered.",
         bullets=["Delivery trips: a truck, a loading depot, its deliveries",
                  "Draft, validated, loaded, delivered or cancelled",
                  "Loading and delivery confirmed in wizards, per compartment",
                  "Total mileage computed from the route"]),
]
OPTIFUEL_STEPS = [
    dict(icon="globe", title="Order", who="Customer", tone="primary",
         how="The portal form, or the sales team", result="A sale order and its constraints"),
    dict(icon="file-json", title="Export", who="Planner", tone="violet",
         how="Orders, trucks and depots to JSON", result="A snapshot in the export history"),
    dict(icon="map", title="Distances", who="GraphHopper", tone="green",
         how="Depot to customer, cached", result="A distance matrix, in km and minutes"),
    dict(icon="sigma", title="Solve", who="PuLP · CBC", tone="amber",
         how="Orders to compartments, a round per truck", result="The day's plan"),
    dict(icon="git-merge", title="Trips", who="Odoo", tone="pink",
         how="A trip per truck, a delivery per order", result="Delivery lines per compartment"),
    dict(icon="container", title="Loading", who="Depot", tone="primary",
         how="Confirm what went into the truck", result="Trip Loaded"),
    dict(icon="badge-check", title="Delivery", who="Driver", tone="green",
         how="Confirm each compartment delivered", result="Trip Delivered"),
    dict(icon="gauge", title="Mileage", who="Fleet", tone="violet",
         how="Kilometres added to each truck", result="Balanced in the next plan"),
]
MILP = [
    "from pulp import LpProblem, LpMaximize, LpVariable, lpSum, PULP_CBC_CMD",
    "",
    'prob = LpProblem("Affectation_Equitable", LpMaximize)',
    'x = LpVariable.dicts("x", [(o, c) for o in O for c in C], cat="Binary")',
    "",
    "# deliver the most fuel, over the fewest kilometres, with fair mileage",
    "prob += tonnage - eps * distance - lambda_fair * imbalance",
    "",
    "for o in O:                         # an order rides one truck at most",
    "    prob += lpSum(x[o, c] for c in C) <= 1",
    "",
    "for c in C:",
    "    for k in comp[c]:               # a compartment carries one product",
    "        prob += lpSum(yDG[o, c, k] + yDE[o, c, k] for o in O) <= 1",
    "    prob += load[c] == sum(caps[c]) * u[c]    # full, or it stays home",
    "    for o1, o2 in pairs:            # one round, no sub-tours (MTZ)",
    "        prob += t[c, o1] - t[c, o2] + n * z[c, o1, o2] <= n - 1",
    "",
    "prob.solve(PULP_CBC_CMD(msg=False))",
]


# ── Repositories ───────────────────────────────────────────────────────────
def buttons(p, items):
    return {key: kit.button(p, icon, label, i * 1.75, trail) for i, (key, icon, label, trail) in enumerate(items)}


def build_skybox(p):
    facts = [("SiOdoo", "Odoo 18", ODOO_C), ("SiPython", "Python 3.10+", PY_C), ("SiPostgresql", "PostgreSQL", PG_C),
             ("smartphone", "Mobile API")]
    assert fact_end(facts) < 552
    out = {"header": kit.header(
        p, intro="Odoo 18 · warehouse module", name="Skybox",
        roles=["Receive, store, pick, pack, ship", "Driven from a mobile app", "A live stock board, by parcel age",
               "Labels printed without a click", "Screens in French and English"],
        facts=facts, badge="In development", tone="amber", art=skybox_art,
        alt="Skybox for Odoo 18: the warehouse integration between Odoo and Skybox, driven by a mobile app. "
            "Receiving, putaway, picking, packing, shipping, labels and tracking. In development.")}
    out.update(("btn-" + k, v) for k, v in buttons(p, [
        ("api", "file-code-2", "Mobile API", "arrow-up-right"), ("install", "download", "Install", "arrow-down"),
        ("portfolio", "globe", "Portfolio", "arrow-up-right"), ("email", "mail", "Email me", "arrow-up-right")]).items())
    titles = [("features", "01", "Features", "What it does",
               "The warehouse, from the receiving desk to the carrier, run from Odoo."),
              ("process", "02", "Process", "Eight steps, end to end",
               "From the receiving agent to the carrier: each step is a call from the app."),
              ("stock", "03", "Stock", "The live stock board",
               "Every location, every parcel, and how long it has been there."),
              ("architecture", "04", "Architecture", "Odoo in the middle",
               "The app, Skybox, the backoffice, Express and the printer all plug into it."),
              ("install", "05", "Setup", "Installation", "Odoo 18, Community or Enterprise, with stock, hr and mail."),
              ("configuration", "06", "Configuration", "Make it yours",
               "Users and roles, API keys, bags and locations, and the print agent."),
              ("api", "07", "Mobile API", "One JSON-RPC API", "Every endpoint is a POST with a Bearer token."),
              ("project", "08", "Project", "Inside the repository", "Folders, translations and what comes next.")]
    out.update(("title-" + k, kit.title(p, i, l, t, s)) for k, i, l, t, s in titles)
    out["features"] = features(p, SKYBOX_FEATURES, "What it does: " + " ".join(
        "%s: %s" % (t, d_) for _, t, d_, _ in SKYBOX_FEATURES))
    out["process"] = flow(p, SKYBOX_STEPS, 4, "The process in eight steps: " + "; ".join(
        "%d. %s (%s): %s, %s" % (i + 1, s["title"], s["who"], s["how"], s["result"]) for i, s in enumerate(SKYBOX_STEPS))
        + ". Order states: New, Picking, Picked, Packed, Ready to ship, Shipped, Past orders.", SKYBOX_STATES)
    out["stock"] = stock_board(p)
    out["architecture"] = skybox_architecture(p)
    out["footer"] = kit.footer(p)
    return out


def build_hr(p):
    facts = [("SiOdoo", "Odoo 18", ODOO_C), ("SiPython", "Python 3.10+", PY_C), ("SiPostgresql", "PostgreSQL", PG_C),
             ("fingerprint", "ZKTeco")]
    assert fact_end(facts) < 552
    out = {"header": kit.header(
        p, intro="Odoo 18 · three HR modules", name="HR Management",
        roles=["Time off, under Moroccan labour law", "Biometric time clocks, synced",
               "Attendance statuses, worked out for you", "Used every day by 200+ employees",
               "Traceable end to end, ISO 9001"],
        facts=facts, badge="In production", art=hr_art,
        alt="HR Management for Odoo 18: three modules for time off, employee records and biometric attendance, "
            "under Moroccan labour law. In production, used every day by more than 200 employees.")}
    out.update(("btn-" + k, v) for k, v in buttons(p, [
        ("procedure", "file-text", "PR-RH-01 procedure", "arrow-up-right"),
        ("install", "download", "Install", "arrow-down"),
        ("portfolio", "globe", "Portfolio", "arrow-up-right"), ("email", "mail", "Email me", "arrow-up-right")]).items())
    titles = [("modules", "01", "Modules", "Three modules, one HR suite",
               "Employee records, time off and biometric attendance, for Odoo 18."),
              ("attendance", "02", "Attendance", "From badge to payroll",
               "Raw punches in, clean attendance out, checked by HR before payroll."),
              ("statuses", "03", "Statuses", "Attendance statuses",
               "Added, never erased: the history of a non-conformity stays intact."),
              ("leave", "04", "Time off", "Leave rules", "Accrual, seniority, expiry and Moroccan public holidays."),
              ("install", "05", "Setup", "Installation",
               "Odoo 18, Python 3.10+, PostgreSQL, and network access to the time clocks."),
              ("operations", "06", "Operations", "Jobs and security", "What runs on its own, and who may change what.")]
    out.update(("title-" + k, kit.title(p, i, l, t, s)) for k, i, l, t, s in titles)
    out["modules"] = columns(p, HR_MODULES, "Three modules: " + " ".join(
        "%s (%s): %s %s." % (m["name"], m["meta"], m["summary"], "; ".join(m["bullets"])) for m in HR_MODULES))
    out["attendance"] = flow(p, HR_STEPS, 3, "From badge to payroll: " + "; ".join(
        "%d. %s (%s): %s, %s" % (i + 1, s["title"], s["who"], s["how"], s["result"]) for i, s in enumerate(HR_STEPS)))
    out["statuses"] = statuses(p, HR_STATUSES, "Attendance statuses: " + "; ".join(
        "%s: %s" % (l, r) for l, r, _ in HR_STATUSES) + ".")
    out["footer"] = kit.footer(p)
    return out


def build_articles(p):
    facts = [("SiOdoo", "Odoo 18", ODOO_C), ("SiPython", "Python", PY_C), ("SiPostgresql", "PostgreSQL", PG_C),
             ("layers", "queue_job")]
    assert fact_end(facts) < 552
    out = {"header": kit.header(
        p, intro="Odoo 18 · catalogue import module", name="App Articles",
        roles=["Spreadsheet rows to Odoo records", "Products with size and colour variants",
               "Categories, prices, bills, transfers", "Queued in batches, tracked live", "Built for the Outletna store"],
        facts=facts, badge="Built for Outletna", art=articles_art,
        alt="App Articles for Odoo 18: imports a store's catalogue from spreadsheets into staging tables, then turns "
            "the rows into products with variants, categories, purchase orders, price lists and stock transfers, in "
            "queued batches. Built for the Outletna store.")}
    out.update(("btn-" + k, v) for k, v in buttons(p, [
        ("install", "download", "Install", "arrow-down"), ("portfolio", "globe", "Portfolio", "arrow-up-right"),
        ("linkedin", "linkedin", "LinkedIn", "arrow-up-right"), ("email", "mail", "Email me", "arrow-up-right")]).items())
    titles = [("features", "01", "Features", "What it does",
               "Five staging tables, five imports, and a queue that does the heavy lifting."),
              ("flow", "02", "Flow", "From spreadsheet to Odoo",
               "Rows land in staging tables, get checked, then become real records in batches."),
              ("models", "03", "Models", "What becomes what", "Each staging table, and the Odoo records it creates."),
              ("install", "04", "Setup", "Installation",
               "Odoo 18 with stock, purchase, account and sale, plus OCA's queue_job.")]
    out.update(("title-" + k, kit.title(p, i, l, t, s)) for k, i, l, t, s in titles)
    out["features"] = features(p, ARTICLES_FEATURES, "What it does: " + " ".join(
        "%s: %s" % (t, d_) for _, t, d_, _ in ARTICLES_FEATURES))
    out["flow"] = flow(p, ARTICLES_STEPS, 3, "From spreadsheet to Odoo: " + "; ".join(
        "%d. %s (%s): %s, %s" % (i + 1, s["title"], s["who"], s["how"], s["result"])
        for i, s in enumerate(ARTICLES_STEPS)))
    out["footer"] = kit.footer(p)
    return out


def build_optifuel(p):
    facts = [("SiOdoo", "Odoo 17", ODOO_C), ("SiPython", "Python", PY_C), ("SiPostgresql", "PostgreSQL", PG_C),
             ("route", "GraphHopper")]
    assert fact_end(facts) < 552
    out = {"header": kit.header(
        p, intro="Odoo 17 · fuel delivery planning", name="Optifuel",
        roles=["Orders in, delivery rounds out", "Truck assignment solved as a MILP",
               "Real road distances from GraphHopper", "One product per compartment", "Fair mileage across the fleet"],
        facts=facts, badge="Final-year project", tone="violet", art=optifuel_art,
        alt="Optifuel for Odoo 17: fuel delivery planning for Afriquia SMDC. Customer orders become delivery rounds: "
            "trucks are assigned by a mixed-integer linear program over real road distances, one product per "
            "compartment, with fair mileage across the fleet. My final-year engineering project.")}
    out.update(("btn-" + k, v) for k, v in buttons(p, [
        ("lab", "route", "Try the route lab", "arrow-up-right"), ("install", "download", "Install", "arrow-down"),
        ("portfolio", "globe", "Portfolio", "arrow-up-right"), ("email", "mail", "Email me", "arrow-up-right")]).items())
    titles = [("modules", "01", "Modules", "Six modules, one chain",
               "From the customer's order to the delivered compartment, for Afriquia SMDC."),
              ("flow", "02", "Flow", "From order to delivery",
               "Each order is planned, loaded and delivered without a phone call."),
              ("model", "03", "Optimization", "How the plan is chosen",
               "A mixed-integer linear program, solved by CBC through PuLP."),
              ("install", "04", "Setup", "Installation",
               "Odoo 17 with sale, stock, fleet and website, plus three Python packages.")]
    out.update(("title-" + k, kit.title(p, i, l, t, s)) for k, i, l, t, s in titles)
    out["modules"] = columns(p, OPTIFUEL_MODULES, "Six modules: " + " ".join(
        "%s (%s): %s %s." % (m["name"], m["meta"], m["summary"], "; ".join(m["bullets"])) for m in OPTIFUEL_MODULES))
    out["flow"] = flow(p, OPTIFUEL_STEPS, 4, "From order to delivery: " + "; ".join(
        "%d. %s (%s): %s, %s" % (i + 1, s["title"], s["who"], s["how"], s["result"])
        for i, s in enumerate(OPTIFUEL_STEPS)))
    out["model"] = kit.about(
        p, code=MILP, tab_label="affectation_optimisation.py", meta="PuLP · CBC",
        alt="The optimization model, condensed from logistique/models/affectation_optimisation.py: maximize the fuel "
            "delivered, minus a small weight on distance and on mileage imbalance between trucks. Each order rides one "
            "truck at most; a compartment carries one product; a truck leaves full or stays at the depot; each truck "
            "makes one round, with sub-tours removed by Miller-Tucker-Zemlin constraints. Solved by CBC through PuLP.",
        kw=kit.KW | {"for", "in", "if", "not", "and", "or", "sum"})
    out["footer"] = kit.footer(p)
    return out


REPOS = {"sky-box": build_skybox, "HR---Management-Odoo18": build_hr, "AppArticles-odoo-18": build_articles,
         "Optifuel-Odoo17": build_optifuel}


def main():
    names = sys.argv[1:] or list(REPOS)
    for repo in names:
        total = 0
        for p in THEMES:
            for name, svg in REPOS[repo](p).items():
                total += save(repo, "%s-%s.svg" % (name, p["name"]), svg)
        print("%-24s %4.0f kB in %s" % (repo, total / 1024, os.path.join(ODOO, repo, "docs", "readme")))


if __name__ == "__main__":
    main()
