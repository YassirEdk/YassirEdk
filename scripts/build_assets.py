#!/usr/bin/env python3
"""Build the animated cards of the GitHub profile README, in dark and light.

    python scripts/build_assets.py

Everything is vector and self-contained, in the portfolio's own design: its
fonts (Playfair Display, Space Grotesk) are embedded, icons are Lucide and
Simple Icons outlines, logos are the portfolio's SVGs, and every animation is
CSS or SMIL, which GitHub keeps when it serves an SVG as an image. Fonts,
logos and icon outlines are read from the portfolio checkout (PORTFOLIO, or
the PORTFOLIO environment variable).
"""
import base64
import html
import io
import json
import math
import os
import re
import subprocess

from PIL import Image, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
PORTFOLIO = os.environ.get("PORTFOLIO", r"C:\Users\USER\Desktop\Portfolios\Portfolio\Eddakhouche-prtfl")
SRC = os.path.join(PORTFOLIO, "src", "assets")
NODE = os.path.join(PORTFOLIO, "node_modules")
PF = os.path.join(SRC, "fonts", "playfair-display-latin.woff2")
SG = os.path.join(SRC, "fonts", "space-grotesk-latin.woff2")

SERIF = "'Playfair Display',Georgia,serif"
SANS = "'Space Grotesk','Segoe UI',system-ui,sans-serif"
MONO = "ui-monospace,Menlo,Consolas,monospace"
MONO_RATIO = 0.6  # every mono run is pinned to this advance with textLength

# The portfolio's two themes (src/index.css), as hex.
DARK = dict(name="dark", bg="#0F1729", card="#182035", border="#2A344B", fg="#F1F3F9",
            muted="#B6C2D8", subtle="#919EB6", primary="#20D3EE", violet="#C4B5FD",
            amber="#F5B342", green="#4BC389", pink="#F9A8D4", shade="#000000")
LIGHT = dict(name="light", bg="#FFFFFF", card="#F5F7FA", border="#DDE0E6", fg="#111827",
             muted="#4C5567", subtle="#656C80", primary="#0E7490", violet="#6D28D9",
             amber="#B35309", green="#15803D", pink="#BE185D", shade="#0F172A")
THEMES = (DARK, LIGHT)

esc = lambda s: html.escape(s, quote=True)


# ── colour ─────────────────────────────────────────────────────────────────
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c)


def mix(a, b, t):
    A, B = rgb(a), rgb(b)
    return hexc([A[i] + (B[i] - A[i]) * t for i in range(3)])


def lum(h):
    r, g, b = (v / 255 for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def brand(c, p):
    """A brand colour as the portfolio wears it: as is on ink, pulled toward
    ink on paper so the yellows and cyans stay visible."""
    if p["name"] == "dark":
        return c
    L = lum(c)
    return mix(c, "#111827", 0.5 if L > 0.6 else 0.25 if L > 0.4 else 0.0)


# ── fonts ──────────────────────────────────────────────────────────────────
def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


_FACES = {
    "serif": ("Playfair Display", "400 900", PF),
    "sans": ("Space Grotesk", "300 700", SG),
}
SUBSET = os.path.join(ROOT, "scripts", "subset_fonts.mjs")
TEXT_RE = re.compile(r"<text\b([^>]*)>(.*?)</text>", re.S)
_SUBSETS = {}


def used_chars(body):
    """The characters each embedded face has to draw in a card."""
    out = {"serif": set(), "sans": set()}
    for attrs, inner in TEXT_RE.findall(body):
        m = re.search(r'font-family="([^"]*)"', attrs)
        kind = {SERIF: "serif", SANS: "sans"}.get(m.group(1)) if m else None
        if kind:
            out[kind].update(html.unescape(re.sub(r"<[^>]+>", "", inner)))
    return out


def font_css(body):
    """@font-face rules for the faces a card uses, each cut down to the
    glyphs it draws (subset_fonts.mjs keeps kerning and the weight axis)."""
    chars = {k: "".join(sorted(v)) for k, v in used_chars(body).items() if v}
    todo = [k for k in chars if (k, chars[k]) not in _SUBSETS]
    if todo:
        jobs = [{"font": _FACES[k][2], "chars": chars[k], "gpos": True} for k in todo]
        r = subprocess.run(["node", SUBSET], input=json.dumps(jobs), capture_output=True, text=True, check=True)
        for k, data in zip(todo, json.loads(r.stdout)):
            _SUBSETS[(k, chars[k])] = data
    return "".join('@font-face{font-family:"%s";font-weight:%s;src:url(data:font/woff;base64,%s) format("woff")}'
                   % (_FACES[k][0], _FACES[k][1], _SUBSETS[(k, chars[k])]) for k in sorted(chars))


_FC = {}


def _font(kind, size, weight):
    k = (kind, size, weight)
    if k not in _FC:
        f = ImageFont.truetype({"serif": PF, "sans": SG}[kind], int(round(size * 8)))
        f.set_variation_by_axes([weight])
        _FC[k] = f
    return _FC[k]


def width(s, kind="sans", size=14, weight=400, ls=0.0):
    if kind == "mono":
        return len(s) * size * MONO_RATIO
    return _font(kind, size, weight).getlength(s) / 8 + ls * len(s)


def wrap(s, maxw, kind="sans", size=14, weight=400):
    lines, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if cur and width(trial, kind, size, weight) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def text(x, y, s, kind="sans", size=14, weight=400, fill="#000", anchor=None, ls=None, extra=""):
    fam = {"serif": SERIF, "sans": SANS, "mono": MONO}[kind]
    a = 'x="%.2f" y="%.2f" font-family="%s" font-size="%s" fill="%s"' % (x, y, fam, size, fill)
    if weight != 400:
        a += ' font-weight="%d"' % weight
    if anchor:
        a += ' text-anchor="%s"' % anchor
    if ls:
        a += ' letter-spacing="%s"' % ls
    if kind == "mono":
        a += ' textLength="%.2f" lengthAdjust="spacing"' % (len(s) * size * MONO_RATIO)
    if extra:
        a += " " + extra
    return "<text %s>%s</text>" % (a, esc(s))


# ── icons and logos ────────────────────────────────────────────────────────
with open(os.path.join(NODE, "react-icons", "si", "index.js"), encoding="utf-8") as _f:
    _SI = _f.read()


def si_paths(name):
    m = re.search(r"module\.exports\.%s = function %s \(props\) \{\s*return GenIcon\((\{.*?\})\)\(props\);"
                  % (name, name), _SI, re.S)
    if not m:
        raise KeyError(name)
    return [c["attr"]["d"] for c in json.loads(m.group(1))["child"] if c["tag"] == "path"]


def bicon(name, x, y, size, color, extra=""):
    """A Simple Icons brand mark, `size` px square, top-left at (x, y)."""
    paths = "".join('<path d="%s"/>' % d for d in si_paths(name))
    return '<g transform="translate(%.2f %.2f) scale(%.4f)" fill="%s"%s>%s</g>' % (
        x, y, size / 24, color, (" " + extra) if extra else "", paths)


_LU = {}


def lucide(name):
    if name not in _LU:
        with open(os.path.join(NODE, "lucide-react", "dist", "esm", "icons", name + ".js"), encoding="utf-8") as f:
            src = f.read()
        els = []
        for tag, attrs in re.findall(r'\[\s*"(\w+)",\s*\{([^}]*)\}\s*\]', src):
            kv = dict(re.findall(r'(\w+):\s*"([^"]*)"', attrs))
            kv.pop("key", None)
            els.append("<%s %s/>" % (tag, " ".join('%s="%s"' % i for i in kv.items())))
        _LU[name] = "".join(els)
    return _LU[name]


def licon(name, x, y, size, color, sw=None, extra=""):
    """A Lucide line icon, `size` px square, top-left at (x, y)."""
    sw = sw or (2.0 if size <= 16 else 1.75)
    return ('<g transform="translate(%.2f %.2f) scale(%.4f)" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" stroke-linejoin="round"%s>%s</g>' % (
                x, y, size / 24, color, sw, (" " + extra) if extra else "", lucide(name)))


def logo_svg(fname, x, y, w, h, fill=None):
    """One of the portfolio's own logo files, inlined as a nested viewport."""
    with open(os.path.join(SRC, "logos", fname), encoding="utf-8") as f:
        src = f.read()
    vb = re.search(r'viewBox="([^"]+)"', src).group(1)
    root_fill = re.search(r"<svg[^>]*\sfill=\"([^\"]+)\"", src)
    inner = re.sub(r"^.*?<svg[^>]*>", "", src, count=1, flags=re.S)
    inner = re.sub(r"</svg>\s*$", "", inner)
    inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S)
    f = fill or (root_fill.group(1) if root_fill else None)
    return '<svg x="%s" y="%s" width="%s" height="%s" viewBox="%s"%s>%s</svg>' % (
        x, y, w, h, vb, (' fill="%s"' % f) if f else "", inner)


def raster(fname, px=84):
    """A company logo, small enough to embed: 2x its 38 px circle, as JPEG."""
    im = Image.open(os.path.join(SRC, fname)).convert("RGB").resize((px, px), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88, optimize=True, progressive=False)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# ── document ───────────────────────────────────────────────────────────────
REDUCE = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def doc(W, H, body, label, css="", defs=""):
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-label="%s">'
            '<title>%s</title><style>%s%s%s</style><defs>%s</defs>%s</svg>'
            % (W, H, W, H, esc(label), esc(label), font_css(defs + body), css, REDUCE, defs, body))


def perimeter(w, h, r):
    return 2 * (w + h) - 8 * r + 2 * math.pi * r


def frame(W, H, R, p, fill=None, light=True, dur=11, delay=0.0, cls="edge"):
    """A card's face and border, with a short light running round its edge
    (the project cards' edge light on the portfolio)."""
    P = perimeter(W - 1, H - 1, R)
    seg = 120
    out = ['<rect x=".5" y=".5" width="%s" height="%s" rx="%s" fill="%s" stroke="%s"/>'
           % (W - 1, H - 1, R, fill or p["bg"], p["border"])]
    css = ""
    if light:
        for sw, op in ((4, 0.22), (1.25, 0.9)):
            out.append('<rect x=".5" y=".5" width="%s" height="%s" rx="%s" fill="none" stroke="%s" '
                       'stroke-opacity="%s" stroke-width="%s" stroke-dasharray="%.1f %.1f" stroke-linecap="round" '
                       'class="%s" style="animation-delay:%ss"/>'
                       % (W - 1, H - 1, R, p["primary"], op, sw, seg, P - seg, cls, delay))
        css = ".%s{animation:%s %ss linear infinite}@keyframes %s{to{stroke-dashoffset:-%.1f}}" % (
            cls, cls, dur, cls, P)
    return "".join(out), css


SOFT = '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.5"/></filter>'


def pct(t, T):
    return "%.3f%%" % (max(0.0, min(1.0, t / T)) * 100)


# ── 1. Header ──────────────────────────────────────────────────────────────
ROLES = ["Odoo Python Developer", "Odoo 17/18 · Python · PostgreSQL", "ERP from specification to production",
         "Route optimization with MILP", "State Engineer · MIAGE 2025"]


def typing(roles, x, y, size, color, cursor_color, start=0.9, per=0.055, hold=2.3, dele=0.022, gap=0.4):
    """Roles typed and deleted in turn: each one is revealed through a clip
    whose width steps one character at a time (SMIL, so it runs as an image)."""
    cw = size * MONO_RATIO
    t, spans = start, []
    for r in roles:
        n = len(r)
        spans.append((t, n))
        t += n * per + hold + n * dele + gap
    T = t
    defs, body, cur = [], [], [(0.0, 0)]
    for i, (t0, n) in enumerate(spans):
        ev = [(0.0, 0)]
        for k in range(1, n + 1):
            ev.append((t0 + k * per, k))
        th = t0 + n * per + hold
        for k in range(1, n + 1):
            ev.append((th + k * dele, n - k))
        cur += ev[1:]
        kt = ";".join("%.5f" % (e[0] / T) for e in ev)
        vals = ";".join("%.2f" % (e[1] * cw) for e in ev)
        base = n * cw if i == 0 else 0
        defs.append('<clipPath id="ty%d"><rect x="%.2f" y="%.2f" width="%.2f" height="%.2f">'
                    '<animate attributeName="width" dur="%.3fs" repeatCount="indefinite" calcMode="discrete" '
                    'keyTimes="%s" values="%s"/></rect></clipPath>'
                    % (i, x - 1, y - size, base + 1, size * 1.5, T, kt, vals))
        body.append('<g clip-path="url(#ty%d)">%s</g>' % (i, text(x, y, roles[i], "mono", size, 500, color)))
    cur.sort()
    kt, vals, last = [], [], None
    for t_, k in cur:
        key = "%.5f" % (t_ / T)
        if kt and key == kt[-1]:
            vals[-1] = "%.2f" % (x + k * cw)
            continue
        kt.append(key)
        vals.append("%.2f" % (x + k * cw))
    body.append('<rect class="blink" x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s">'
                '<animate attributeName="x" dur="%.3fs" repeatCount="indefinite" calcMode="discrete" '
                'keyTimes="%s" values="%s"/></rect>'
                % (x + len(roles[0]) * cw + 1, y - size * 0.84, max(2.0, cw * 0.18), size * 1.06, cursor_color,
                   T, ";".join(kt), ";".join(vals)))
    return "".join(defs), "".join(body)


def iso_cube(cx, cy, s, p):
    d = p["name"] == "dark"
    a = s * math.cos(math.radians(30))
    faces = [
        # points, unit-square → face matrix, logo, brand colour, tint
        ([(cx, cy - s), (cx + a, cy - s / 2), (cx, cy), (cx - a, cy - s / 2)],
         (a, -s / 2, a, s / 2, cx - a, cy - s / 2), "odoo.svg", "#C26FB1" if d else "#875A7B", 0.32),
        ([(cx - a, cy - s / 2), (cx, cy), (cx, cy + s), (cx - a, cy + s / 2)],
         (a, s / 2, 0, s, cx - a, cy - s / 2), "python.svg", "#FFD343" if d else "#B58900", 0.24),
        ([(cx, cy), (cx + a, cy - s / 2), (cx + a, cy + s / 2), (cx, cy + s)],
         (a, -s / 2, 0, s, cx, cy), "postgresql.svg", "#6E9FE0" if d else "#336791", 0.22),
    ]
    out = []
    for pts, M, logo, col, tint in faces:
        poly = " ".join("%.2f,%.2f" % q for q in pts)
        out.append('<polygon points="%s" fill="%s"/>' % (poly, p["bg"]))
        out.append('<polygon points="%s" fill="%s" fill-opacity="%s"/>' % (poly, col, tint if d else tint * 0.7))
        fill = col if logo == "odoo.svg" else None
        out.append('<g transform="matrix(%.3f %.3f %.3f %.3f %.3f %.3f) translate(.17 .17) scale(.66)">%s</g>'
                   % (M + (logo_svg(logo, 0, 0, 1, 1, fill),)))
        out.append('<polygon points="%s" fill="url(#sheen)"/>' % poly)
        out.append('<polygon points="%s" fill="none" stroke="%s" stroke-opacity=".75" stroke-width="1.3" '
                   'stroke-linejoin="round"/>' % (poly, col))
    # the near edges catch the light
    out.append('<path d="M%.2f %.2fL%.2f %.2fL%.2f %.2fM%.2f %.2fL%.2f %.2f" fill="none" stroke="#fff" '
               'stroke-opacity="%s" stroke-width="1.2" stroke-linecap="round"/>'
               % (cx - a, cy - s / 2, cx, cy, cx + a, cy - s / 2, cx, cy, cx, cy + s, ".35" if d else ".9"))
    return "".join(out)


FACTS = [("map-pin", "Casablanca, Morocco"), ("briefcase", "MedAfrica Logistics"),
         ("graduation-cap", "EMSI · State Engineer, MIAGE"), ("languages", "Arabic · French · English")]
ALT = "Yassir Eddakhouche, Odoo Python Developer and State Engineer (MIAGE), Casablanca, Morocco"


def header(p, intro="Hi there, I'm", name="Yassir Eddakhouche", roles=ROLES, facts=FACTS,
           badge="Open to opportunities", art=None, alt=ALT, tone="green"):
    """The top card. The profile's by default; the portfolio's README passes
    its own words, brand marks among the facts (("SiReact", text, colour)),
    and `art`, a function of the palette giving (svg, css, defs) for the
    right-hand side in place of the cube."""
    W, H, R = 880, 300, 20
    d = p["name"] == "dark"
    defs = []
    for gid, col, op in (("ga1", "#20D3EE", .20 if d else .13), ("ga2", "#8B5CF6", .16 if d else .08),
                         ("ga3", "#3B82F6", .13 if d else .07)):
        defs.append('<radialGradient id="%s"><stop offset="0" stop-color="%s" stop-opacity="%s"/>'
                    '<stop offset=".45" stop-color="%s" stop-opacity="%.3f"/>'
                    '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
                    % (gid, col, op, col, op * 0.38, col))
    for gid, col in (("gl1", "#C26FB1"), ("gl2", "#FFD343"), ("gl3", "#6E9FE0")):
        defs.append('<radialGradient id="%s"><stop offset="0" stop-color="%s" stop-opacity="%s"/>'
                    '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
                    % (gid, col, .34 if d else .22, col))
    defs.append('<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">'
                '<path d="M32 0H0V32" fill="none" stroke="%s" stroke-opacity="%s"/></pattern>'
                % (p["fg"], .05 if d else .06))
    defs.append('<radialGradient id="fadeg" cx=".66" cy=".38" r=".7"><stop offset="0" stop-color="#fff"/>'
                '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                '<mask id="fade"><rect width="%d" height="%d" fill="url(#fadeg)"/></mask>' % (W, H))
    defs.append('<clipPath id="cardclip"><rect width="%d" height="%d" rx="%d"/></clipPath>' % (W, H, R))
    sweep_c, sweep_o = ("#FFFFFF", .055) if d else (p["primary"], .06)
    defs.append('<linearGradient id="sweepg" x1="0" x2="1"><stop offset="0" stop-color="%s" stop-opacity="0"/>'
                '<stop offset=".5" stop-color="%s" stop-opacity="%s"/><stop offset="1" stop-color="%s" '
                'stop-opacity="0"/></linearGradient>' % (sweep_c, sweep_c, sweep_o, sweep_c))
    defs.append('<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" '
                'stop-opacity="%s"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                % (".16" if d else ".55"))
    defs.append('<radialGradient id="shg"><stop offset="0" stop-color="%s" stop-opacity="%s"/>'
                '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
                % (p["shade"], ".6" if d else ".2", p["shade"]))

    face, edge_css = frame(W, H, R, p, fill="none", dur=12)
    body = ['<g clip-path="url(#cardclip)"><rect width="%d" height="%d" fill="%s"/>' % (W, H, p["bg"]),
            '<g class="a1"><circle cx="150" cy="20" r="340" fill="url(#ga1)"/></g>',
            '<g class="a2"><circle cx="840" cy="40" r="300" fill="url(#ga2)"/></g>',
            '<g class="a3"><circle cx="520" cy="350" r="280" fill="url(#ga3)"/></g>',
            '<rect width="%d" height="%d" fill="url(#grid)" mask="url(#fade)"/>' % (W, H),
            '<rect class="sweep" x="-180" y="-60" width="150" height="420" fill="url(#sweepg)"/></g>',
            face]

    # wordmark, as in the portfolio's header
    body.append('<text x="36" y="47" font-family="%s" font-size="14" font-weight="700" letter-spacing="1.12">'
                '<tspan fill="%s">&lt;</tspan><tspan fill="%s"> EDDAKHOUCHE </tspan><tspan fill="%s">/&gt;</tspan>'
                '</text>' % (MONO, p["primary"], p["fg"], p["primary"]))
    # availability
    label = badge
    lw = width(label, "sans", 12.5, 500)
    pw = 36 + lw + 14
    px, py = W - 36 - pw, 26
    body.append('<rect x="%.2f" y="%s" width="%.2f" height="28" rx="14" fill="%s" fill-opacity=".1" stroke="%s" '
                'stroke-opacity=".4"/>' % (px, py, pw, p[tone], p[tone]))
    body.append('<circle class="ping" cx="%.2f" cy="%s" r="3.5" fill="%s"/><circle cx="%.2f" cy="%s" r="3.5" fill="%s"/>'
                % (px + 17, py + 14, p[tone], px + 17, py + 14, p[tone]))
    body.append(text(px + 28, py + 18.5, label, "sans", 12.5, 500, p[tone]))

    # name
    body.append(text(36, 108, intro, "mono", 13, 400, p["subtle"], extra='class="rise r1"'))
    nw = width(name + ".", "serif", 58, 500, -1.16)
    assert nw < 600, nw
    body.append('<text class="rise r2" x="34" y="166" font-family="%s" font-size="58" font-weight="500" '
                'letter-spacing="-1.16" fill="%s">%s<tspan fill="%s">.</tspan></text>'
                % (SERIF, p["fg"], name, p["primary"]))
    body.append('<g class="rule"><line x1="36" y1="188" x2="76" y2="188" stroke="%s" stroke-width="1.5"/>'
                '<circle cx="79" cy="188" r="2.75" fill="%s"/></g><circle class="ping" cx="79" cy="188" r="2.75" '
                'fill="%s"/>' % (p["primary"], p["primary"], p["primary"]))

    # roles, typed
    size = 16.5
    body.append(text(36, 228, ">", "mono", size, 500, p["subtle"]))
    tdefs, tbody = typing(roles, 36 + 2 * size * MONO_RATIO, 228, size, p["primary"], p["primary"])
    defs.append(tdefs)
    body.append(tbody)

    # facts, each with its icon
    x, y = 36, 270
    for fact in facts:
        icon, s = fact[0], fact[1]
        sw = width(s, "sans", 13.5, 400)
        if icon.startswith("Si"):
            body.append(bicon(icon, x, y - 12.5, 15, icon_color(fact[2], p)))
        else:
            body.append(licon(icon, x, y - 12.5, 15, p["subtle"]))
        body.append(text(x + 21, y, s, "sans", 13.5, 400, p["muted"]))
        x += 21 + sw + 22
    assert x < (W - 10 if art is None else W - 300), x

    art_css = ""
    if art is not None:
        art_svg, art_css, art_defs = art(p)
        body.append(art_svg)
        defs.append(art_defs)
    else:
        # the cube, floating over a glow that takes each face's colour in turn
        cx, cy, s = 742, 138, 62
        body.append('<circle class="g1" cx="%d" cy="%d" r="118" fill="url(#gl1)"/>'
                    '<circle class="g2" cx="%d" cy="%d" r="118" fill="url(#gl2)"/>'
                    '<circle class="g3" cx="%d" cy="%d" r="118" fill="url(#gl3)"/>'
                    % (cx, cy + 14, cx, cy + 14, cx, cy + 14))
        body.append('<ellipse class="shadow" cx="%d" cy="%d" rx="74" ry="14" fill="url(#shg)"/>' % (cx, cy + s + 30))
        body.append('<g class="bob">%s</g>' % iso_cube(cx, cy, s, p))

    css = (edge_css + art_css +
           ".a1{animation:d1 18s ease-in-out infinite alternate}.a2{animation:d2 22s ease-in-out infinite alternate}"
           ".a3{animation:d3 20s ease-in-out infinite alternate}"
           "@keyframes d1{50%{transform:translate(110px,40px)}100%{transform:translate(40px,-30px)}}"
           "@keyframes d2{50%{transform:translate(-120px,50px)}100%{transform:translate(-40px,-20px)}}"
           "@keyframes d3{50%{transform:translate(-90px,-50px)}100%{transform:translate(60px,-20px)}}"
           ".sweep{animation:sweep 9s cubic-bezier(.4,0,.2,1) 1.5s infinite}"
           "@keyframes sweep{0%{transform:translateX(0) skewX(-18deg)}55%,100%{transform:translateX(1240px) skewX(-18deg)}}"
           ".bob{animation:bob 6s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-10px)}}"
           ".shadow{transform-box:fill-box;transform-origin:center;animation:sh 6s ease-in-out infinite}"
           "@keyframes sh{50%{transform:scale(.8);opacity:.55}}"
           ".g1,.g2,.g3{opacity:0;animation:gl 12s ease-in-out infinite}.g2{animation-delay:-4s}.g3{animation-delay:-8s}"
           ".g1{opacity:1}@keyframes gl{0%,100%{opacity:0}18%,38%{opacity:1}58%{opacity:0}}"
           ".rule{transform-box:fill-box;transform-origin:left center;animation:rule .9s cubic-bezier(.22,1,.36,1) .7s backwards}"
           "@keyframes rule{from{transform:scaleX(0)}}"
           ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2.4s cubic-bezier(0,0,.2,1) infinite}"
           "@keyframes ping{0%{transform:scale(1);opacity:.75}80%,100%{transform:scale(3.4);opacity:0}}"
           ".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
           ".rise{animation:rise .9s cubic-bezier(.22,1,.36,1) backwards}.r1{animation-delay:.1s}.r2{animation-delay:.25s}"
           "@keyframes rise{from{opacity:0;transform:translateY(10px)}}")
    return doc(W, H, "".join(body), alt, css, "".join(defs))


# ── 2. Buttons ─────────────────────────────────────────────────────────────
BUTTONS = [("portfolio", "globe", "Portfolio"), ("linkedin", "linkedin", "LinkedIn"),
           ("email", "mail", "Email me"), ("cv", "file-down", "Download CV")]


def button(p, icon, label, delay, trail="arrow-up-right"):
    H = 48
    lw = width(label, "sans", 15, 600)
    W = int(math.ceil(20 + 18 + 10 + lw + 14 + 14 + 20))
    face, css = frame(W, H, H / 2, p, fill=p["bg"], dur=7, delay=delay)
    body = [face,
            licon(icon, 20, 15, 18, p["primary"]),
            text(48, 29.5, label, "sans", 15, 600, p["fg"]),
            licon(trail, W - 20 - 14, 17, 14, p["subtle"])]
    return doc(W, H, "".join(body), label, css)


def pill(kind):
    """Small theme-neutral links under each project: solid, so they read on
    either GitHub theme."""
    icon, label, fill, stroke, fg = {
        "live": ("globe", "Live site", "#0E7490", "#0E7490", "#FFFFFF"),
        "code": ("github", "Source code", "#182035", "#2A344B", "#F1F3F9"),
    }[kind]
    H = 32
    lw = width(label, "sans", 13, 600)
    W = int(math.ceil(14 + 15 + 8 + lw + 14))
    body = ('<rect x=".5" y=".5" width="%s" height="%s" rx="%s" fill="%s" stroke="%s"/>%s%s'
            % (W - 1, H - 1, (H - 1) / 2, fill, stroke, licon(icon, 14, 8.5, 15, fg),
               text(37, 20.5, label, "sans", 13, 600, fg)))
    return doc(W, H, body, label)


# ── 3. Stats ───────────────────────────────────────────────────────────────
STATS = [("200", "+", "employees use my solutions every day", "users"),
         ("5", "+", "ERP solutions running in production", "server"),
         ("10", "+", "projects delivered, spec to launch", "rocket"),
         ("2025", "", "State Engineer, MIAGE graduate", "graduation-cap")]


def stats(p):
    W, H, gap = 880, 142, 12
    tw = (W - 3 * gap) / 4
    size, weight = 40, 600
    dw = max(width(str(k), "sans", size, weight) for k in range(10))
    lh = 52
    defs, body, css = [], [], []
    for i, (num, suf, label, icon) in enumerate(STATS):
        x = i * (tw + gap)
        face, ecss = frame(int(tw), H, 16, p, fill=p["bg"], dur=10, delay=i * 2.5, cls="e%d" % i)
        body.append('<g transform="translate(%.2f 0)">%s</g>' % (x, face))
        css.append(ecss)
        body.append(licon(icon, x + tw - 20 - 18, 20, 18, p["subtle"]))
        x0, base = x + 20, 68
        defs.append('<clipPath id="oc%d"><rect x="%.2f" y="%d" width="%.2f" height="%d"/></clipPath>'
                    % (i, x0 - 2, base - size - 4, len(num) * dw + 4, size + 16))
        for j, ch in enumerate(num):
            dgt = int(ch)
            col = ('<text font-family="%s" font-size="%s" font-weight="%d" fill="%s" text-anchor="middle">%s</text>'
                   % (SANS, size, weight, p["fg"], "".join('<tspan x="%.2f" y="%d">%d</tspan>'
                                                         % (x0 + j * dw + dw / 2, base + k * lh, k % 10)
                                                         for k in range(0, 10 + dgt + 1))))
            begin = 0.5 + i * 0.18 + j * 0.09
            dur = begin + 1.9
            body.append('<g clip-path="url(#oc%d)"><g transform="translate(0 %d)">%s'
                        '<animateTransform attributeName="transform" type="translate" dur="%.2fs" fill="freeze" '
                        'calcMode="spline" keyTimes="0;%.4f;1" keySplines="0 0 1 1;.16 1 .3 1" '
                        'values="0 0;0 0;0 %d"/></g></g>'
                        % (i, -(10 + dgt) * lh, col, dur, begin / dur, -(10 + dgt) * lh))
        if suf:
            body.append(text(x0 + len(num) * dw + 2, base, suf, "sans", size, weight, p["primary"]))
        for k, line in enumerate(wrap(label, tw - 40, "sans", 13.5)):
            body.append(text(x0, 100 + k * 19, line, "sans", 13.5, 400, p["muted"]))
    return doc(W, H, "".join(body), "200+ employees use my solutions every day; 5+ ERP solutions in production; "
               "10+ projects delivered; State Engineer, MIAGE 2025", "".join(css), "".join(defs))


# ── 4. Section titles ──────────────────────────────────────────────────────
TITLES = [
    ("about", "01", "About", "About me",
     "An Odoo developer who takes ERP projects from specification to production."),
    ("experience", "02", "Experience", "Professional journey",
     "From network security to ERP: projects taken from specification all the way to production."),
    ("stack", "03", "Skills", "Tech stack",
     "Odoo at the core, and everything around it it takes to ship: integrations, data, tooling."),
    ("projects", "04", "Projects", "Selected projects",
     "Personal and client work, from concept to production. Click a preview to open it."),
    ("certifications", "05", "Certifications", "Certificates & courses",
     "A selection of verifiable certificates. The full collection lives on LinkedIn."),
    ("activity", "06", "Activity", "On GitHub",
     "My contributions over the last year, eaten one square at a time."),
]


def title(p, idx, label, ttl, sub):
    W, H = 880, 130
    body = [text(1, 16, idx, "mono", 12, 400, p["primary"]),
            text(1 + 2 * 12 * MONO_RATIO + 12, 16, label, "mono", 12, 400, p["subtle"]),
            '<text x="0" y="66" font-family="%s" font-size="40" font-weight="500" letter-spacing="-.8" fill="%s">'
            '%s</text>' % (SERIF, p["fg"], esc(ttl)),
            '<g class="rule"><line x1="1" y1="88" x2="41" y2="88" stroke="%s" stroke-width="1.5"/>'
            '<circle cx="44" cy="88" r="2.75" fill="%s"/></g><circle class="ping" cx="44" cy="88" r="2.75" '
            'fill="%s"/>' % (p["primary"], p["primary"], p["primary"]),
            text(0, 120, sub, "sans", 15, 400, p["muted"])]
    css = (".rule{transform-box:fill-box;transform-origin:left center;animation:rule 1s cubic-bezier(.22,1,.36,1) .3s backwards}"
           "@keyframes rule{from{transform:scaleX(0)}}"
           ".ping{opacity:0;transform-box:fill-box;transform-origin:center;animation:ping 2.6s cubic-bezier(0,0,.2,1) 1s 3}"
           "@keyframes ping{0%{transform:scale(1);opacity:.75}80%,100%{transform:scale(3.4);opacity:0}}")
    return doc(W, H, "".join(body), "%s: %s" % (ttl, sub), css)


# ── 5. About: an Odoo model that types itself ──────────────────────────────
CODE = [
    "from odoo import api, fields, models",
    "",
    "",
    "class YassirEddakhouche(models.Model):",
    '    _name = "developer.profile"',
    '    _description = "Odoo Python Developer, State Engineer (MIAGE)"',
    "",
    '    company = fields.Char(default="MedAfrica Logistics")',
    '    based_in = fields.Char(default="Casablanca, Morocco")',
    '    degree = fields.Char(default="EMSI, State Engineer in MIAGE, 2025")',
    '    languages = fields.Char(default="Arabic, French, English")',
    '    stack = ["Odoo 17/18", "Python", "PostgreSQL", "OWL", "QWeb", "PrestaShop"]',
    "",
    "    @api.model",
    "    def ship(self, idea):",
    '        """From specification to production, used daily by 200+ people."""',
    '        return self.env["erp.solution"].create({"spec": idea, "state": "live"})',
]
KW = {"from", "import", "class", "def", "return", "self", "True", "False", "None"}
TOKEN = re.compile(r'#.*|"""[^"]*"""|"[^"]*"|@[\w.]+|\d+\+?|\w+|\s+|.')


def highlight(line, p, kw=KW):
    out, col, prev = [], 0, ""
    toks = TOKEN.findall(line)
    for i, tk in enumerate(toks):
        nxt = next((t for t in toks[i + 1:] if not t.isspace()), "")
        if tk.isspace():
            col += len(tk)
            continue
        if tk.startswith("#"):
            c = p["subtle"]
        elif tk.startswith('"""'):
            c = p["green"]
        elif tk.startswith('"'):
            c = p["amber"]
        elif tk.startswith("@"):
            c = p["pink"]
        elif tk in kw:
            c = p["violet"]
        elif prev in ("class", "def") or (nxt == "(" and tk[0].isalpha()):
            c = p["primary"]
        elif tk[0].isdigit():
            c = p["amber"]
        elif tk[0].isalpha() or tk[0] == "_":
            c = p["fg"]
        else:
            c = p["subtle"]
        out.append((col, tk, c))
        col += len(tk)
        prev = tk
    return out


ABOUT_ALT = ("About me, written as an Odoo model: Odoo Python Developer at MedAfrica "
             "Logistics, based in Casablanca, State Engineer in MIAGE from EMSI (2025), speaks Arabic, French "
             "and English; stack: Odoo 17/18, Python, PostgreSQL, OWL, QWeb, PrestaShop.")


def about(p, code=CODE, tab_label="yassir_eddakhouche.py", meta="Odoo 18 · Python 3", alt=ABOUT_ALT, kw=KW):
    """A source file that types itself line by line. The profile's own by
    default; the module READMEs pass theirs."""
    CODE = code
    W, R = 880, 18
    size, lh = 14, 24
    cw = size * MONO_RATIO
    bar, top = 46, 46 + 22
    H = top + len(CODE) * lh + 18
    X0 = 68
    defs = ['<clipPath id="code"><rect x="1" y="%d" width="%d" height="%d"/></clipPath>' % (bar, W - 2, H - bar - 1)]
    face, ecss = frame(W, H, R, p, fill=p["bg"], dur=13)
    body = [face,
            '<path d="M1 %d V%d Q1 1 %d 1 H%d Q%d 1 %d %d V%d Z" fill="%s"/>' % (bar, R, R, W - R, W - 1, W - 1, R, bar, p["card"]),
            '<line x1="1" y1="%d" x2="%d" y2="%d" stroke="%s"/>' % (bar, W - 1, bar, p["border"])]
    for k in range(3):
        body.append('<circle cx="%d" cy="23" r="5.5" fill="%s" fill-opacity=".45"/>' % (24 + 18 * k, p["subtle"]))
    tabw = 16 + 15 + 9 + len(tab_label) * 12.5 * MONO_RATIO + 18
    body.append('<path d="M84 %d V18 Q84 10 92 10 H%.2f Q%.2f 10 %.2f 18 V%d Z" fill="%s"/>'
                % (bar + 1, 84 + tabw - 8, 84 + tabw, 84 + tabw, bar + 1, p["bg"]))
    body.append('<line x1="84" y1="10.5" x2="%.2f" y2="10.5" stroke="%s" stroke-width="1.5"/>' % (84 + tabw, p["primary"]))
    body.append(bicon("SiPython", 100, 20.5, 15, brand("#4B8BBE", p) if p["name"] == "light" else "#6FA8DC"))
    body.append(text(124, 32.5, tab_label, "mono", 12.5, 400, p["fg"]))
    body.append(text(W - 22, 31, meta, "mono", 11.5, 400, p["subtle"], anchor="end"))

    # timing: each line types in turn, then the file holds, fades, and starts over
    t, times = 0.8, []
    for line in CODE:
        n = len(line.strip())
        dur = 0.1 if n == 0 else 0.1 + n * 0.0115
        times.append((t, t + dur))
        t += dur + (0.08 if n else 0.0)
    T = t + 8.0
    fade0, fade1 = T - 1.0, T - 0.35

    rows, covers, css = [], [], [ecss]
    for i, line in enumerate(CODE):
        y = top + i * lh + 4
        rows.append(text(48, y, str(i + 1), "mono", 12.5, 400, p["subtle"], anchor="end",
                         extra='fill-opacity=".55" class="g%d"' % i))
        css.append(".g%d{animation:g%d %.2fs infinite}@keyframes g%d{0%%,%s{opacity:0}%s,100%%{opacity:1}}"
                   % (i, i, T, i, pct(times[i][0], T), pct(times[i][0] + 0.01, T)))
        for col, tk, c in highlight(line, p, kw):
            rows.append(text(X0 + col * cw, y, tk, "mono", size, 400, c))
        n = len(line.strip())
        if n:
            ind = len(line) - len(line.lstrip())
            a, b = times[i]
            covers.append('<rect class="c%d" x="%.2f" y="%.2f" width="%.2f" height="%d" fill="%s"/>'
                          % (i, X0 + ind * cw - 1, y - 16, n * cw + 2, 22, p["bg"]))
            css.append(".c%d{transform-box:fill-box;transform-origin:right center;transform:scaleX(0);"
                       "animation:k%d %.2fs infinite}"
                       "@keyframes k%d{0%%{transform:scaleX(1)}%s{transform:scaleX(1);animation-timing-function:steps(%d,end)}"
                       "%s{transform:scaleX(0)}%s{transform:scaleX(0)}%s{transform:scaleX(1)}100%%{transform:scaleX(1)}}"
                       % (i, i, T, i, pct(a, T), n, pct(b, T), pct(fade1, T), pct(fade1 + 0.05, T)))
    # cursor and the current-line band follow the typing
    frames, band = [], []
    for i, line in enumerate(CODE):
        a, b = times[i]
        ind = len(line) - len(line.lstrip())
        n = len(line.strip())
        x1, x2 = X0 + ind * cw, X0 + (ind + n) * cw
        yy = top + i * lh + 4 - 15
        frames.append((a, x1, yy, n))
        frames.append((b, x2, yy, 0))
        band.append((a, top + i * lh - 13))
    kf = ["0%%{transform:translate(%.2fpx,%.2fpx)}" % (frames[0][1], frames[0][2])]
    for t_, x_, y_, n in frames:
        kf.append("%s{transform:translate(%.2fpx,%.2fpx)%s}"
                  % (pct(t_, T), x_, y_, (";animation-timing-function:steps(%d,end)" % n) if n else ""))
    kf.append("100%%{transform:translate(%.2fpx,%.2fpx)}" % (frames[-1][1], frames[-1][2]))
    css.append(".cur{animation:cur %.2fs infinite}@keyframes cur{%s}" % (T, "".join(kf)))
    kb = ["0%%{transform:translateY(%.2fpx)}" % band[0][1]]
    kb += ["%s{transform:translateY(%.2fpx)}" % (pct(t_, T), y_) for t_, y_ in band]
    css.append(".band{animation:band %.2fs steps(1,end) infinite}@keyframes band{%s}" % (T, "".join(kb)))
    css.append(".code{animation:fade %.2fs infinite}@keyframes fade{0%%,%s{opacity:1}%s,100%%{opacity:0}}"
               % (T, pct(fade0, T), pct(fade1, T)))
    css.append(".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}")
    last_y = top + (len(CODE) - 1) * lh
    body.append('<g clip-path="url(#code)"><g class="code">'
                '%s%s<rect class="band" x="1" y="0" width="%d" height="%d" fill="%s" fill-opacity="%s" '
                'transform="translate(0 %.2f)"/>'
                '<g class="cur" transform="translate(%.2f %.2f)"><rect class="blink" width="2" height="19" fill="%s"/></g>'
                '</g></g>'
                % ("".join(rows), "".join(covers), W - 2, lh, p["fg"], ".035" if p["name"] == "dark" else ".045",
                   last_y - 13, X0 + len(CODE[-1]) * cw, last_y + 4 - 15, p["primary"]))
    return doc(W, H, "".join(body), alt, "".join(css), "".join(defs))


# ── 6. Experience timeline ─────────────────────────────────────────────────
GROUPS = [
    dict(company="MedAfrica Logistics", logo="MEDAF-WWE-MOBLOG3.png", initials="MA",
         meta="Casablanca, Morocco · On-site · Jan 2026 – Present", roles=[
             dict(title="Odoo Junior Developer", kind="Full-time", dates="Aug 2026 – Present", current=True,
                  desc="Skybox: the whole warehouse run in Odoo 18, from receiving to shipping. A 30-endpoint "
                       "mobile API with five roles, automated picking, Express labels printed by a Python agent, "
                       "a live stock board, and protection against brute force and double scans.",
                  metrics=[("30", "mobile API endpoints"), ("8 steps", "receiving to shipping"),
                           ("12,000+", "lines of Python")]),
             dict(title="Odoo Junior Developer", kind="Internship", dates="Jan – Jul 2026",
                  desc="Designed and shipped two complete Odoo solutions on my own: an HR system with biometric "
                       "time clocks, and the Outletna e-commerce platform synced with PrestaShop.",
                  metrics=[("200+", "daily employees"), ("5", "business modules"), ("Intern to CDI", "hired full-time")]),
         ]),
    # The school's mark from its logo, without the tagline, which is too
    # small to read at that size; kept in this repository.
    dict(company="EMSI", logo=os.path.join(ROOT, "scripts", "logos", "emsi.png"), initials="EM", meta="Moroccan School of Engineering Sciences · Casablanca",
         roles=[dict(title="State Engineer, MIAGE", kind="Degree", dates="Jul 2025",
                     desc="Five years of computer science and information systems, crowned by the state "
                          "engineering degree.",
                     metrics=[("5 years", "of study"), ("MIAGE", "major"), ("2025", "graduating class")])]),
    dict(company="AKWA Group · Afriquia SMDC", logo="download.jpg", initials="AK",
         meta="Casablanca, Morocco · On-site · Mar – Sep 2025", roles=[
             dict(title="Odoo Junior Developer", kind="Final-year project", dates="Mar – Sep 2025",
                  desc="Optifuel: digitized the order-to-delivery chain and planned the truck routes as a "
                       "mixed-integer linear program in Python, on real distances from GraphHopper.",
                  metrics=[("~200", "trucks / day"), ("12", "Scrum sprints"), ("MILP", "route optimization")])]),
    dict(company="Afriquia Gaz Maroc", logo="afriquia_gaz_logo.jpg", initials="AG",
         meta="Casablanca, Morocco · On-site · Aug 2023", roles=[
             dict(title="Intern", kind="Internship", dates="Aug 2023",
                  desc="Deployed a network access control (NAC) solution with PacketFence, with switch "
                       "configuration and centralized authentication.",
                  metrics=[("NAC", "PacketFence"), ("Auth", "centralized")])]),
]


def timeline(p):
    W, R, PAD = 880, 20, 28
    SX, X0 = 58, 104
    CW = W - X0 - PAD
    d = p["name"] == "dark"
    defs = ['<radialGradient id="tglow"><stop offset="0" stop-color="%s" stop-opacity=".55"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (p["primary"], p["primary"])]
    body, nodes, y = [], [], PAD + 4
    for g in GROUPS:
        ny = y + 22
        nodes.append((ny, g))
        body.append(text(X0, y + 19, g["company"], "sans", 17.5, 600, p["fg"]))
        body.append(text(X0, y + 41, g["meta"], "sans", 13, 400, p["subtle"]))
        y += 58
        for ri, r in enumerate(g["roles"]):
            if ri:
                # the step up from the role below, as on the portfolio
                body.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-dasharray="3 4"/>'
                            % (X0 + 26, y, X0 + 26, y + 34, p["primary"]))
                body.append(licon("arrow-up", X0 + 38, y + 10, 14, p["primary"]))
                body.append(text(X0 + 58, y + 22, "Hired full-time", "sans", 12.5, 500, p["primary"]))
                y += 34
            pad = 18
            lines = wrap(r["desc"], CW - 2 * pad, "sans", 13.5)
            ch = pad + 24 + 10 + len(lines) * 20 + 12 + 30 + pad
            body.append('<rect x="%d" y="%d" width="%d" height="%d" rx="14" fill="%s" stroke="%s"/>'
                        % (X0, y, CW, ch, p["card"], p["border"]))
            tx = X0 + pad
            body.append(text(tx, y + pad + 15, r["title"], "sans", 15.5, 600, p["fg"]))
            bx = tx + width(r["title"], "sans", 15.5, 600) + 10
            for lbl, col in ((r["kind"], p["primary"]),) + ((("Current", p["green"]),) if r.get("current") else ()):
                bw = width(lbl, "sans", 11.5, 500) + 18
                body.append('<rect x="%.2f" y="%d" width="%.2f" height="21" rx="10.5" fill="%s" fill-opacity=".1" '
                            'stroke="%s" stroke-opacity=".35"/>' % (bx, y + pad + 1, bw, col, col))
                body.append(text(bx + 9, y + pad + 15.5, lbl, "sans", 11.5, 500, col))
                bx += bw + 6
            body.append(text(X0 + CW - pad, y + pad + 15, r["dates"], "mono", 12, 400, p["subtle"], anchor="end"))
            for k, line in enumerate(lines):
                body.append(text(tx, y + pad + 44 + k * 20, line, "sans", 13.5, 400, p["muted"]))
            mx, my = tx, y + pad + 24 + 10 + len(lines) * 20 + 12
            for val, lbl in r["metrics"]:
                vw = width(val, "sans", 13, 600)
                lw = width(lbl, "sans", 12.5, 400)
                mw = 12 + vw + 6 + lw + 12
                body.append('<rect x="%.2f" y="%d" width="%.2f" height="30" rx="8" fill="%s" fill-opacity="%s" '
                            'stroke="%s" stroke-opacity=".09"/>' % (mx, my, mw, p["fg"], ".04" if d else ".03", p["fg"]))
                body.append(text(mx + 12, my + 19.5, val, "sans", 13, 600, p["fg"]))
                body.append(text(mx + 12 + vw + 6, my + 19.5, lbl, "sans", 12.5, 400, p["muted"]))
                mx += mw + 8
            y += ch
        y += 30
    H = int(y - 30 + PAD)

    # the spine, its drawn route and the stops on it
    top, bot = nodes[0][0], nodes[-1][0]
    L = bot - top
    T, t0, t1 = 12.0, 0.4, 3.6
    reach = lambda ny: t0 + (t1 - t0) * (ny - top) / L
    spine = ['<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1.5"/>' % (SX, top, SX, bot, p["border"]),
             '<line class="fill" x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1.5" '
             'stroke-dasharray="%.1f" stroke-dashoffset="0"/>' % (SX, top, SX, bot, p["primary"], L),
             '<circle class="truck" cx="%d" cy="%d" r="12" fill="url(#tglow)"/><circle class="truck" cx="%d" cy="%d" '
             'r="4" fill="%s"/>' % (SX, top, SX, top, p["primary"])]
    css = [".fill{animation:fill %.1fs infinite}@keyframes fill{0%%,%s{stroke-dashoffset:%.1f;opacity:1;"
           "animation-timing-function:cubic-bezier(.45,0,.25,1)}%s{stroke-dashoffset:0}%s{opacity:1}%s,100%%{opacity:0;"
           "stroke-dashoffset:0}}" % (T, pct(t0, T), L, pct(t1, T), pct(T - 1.2, T), pct(T - 0.5, T)),
           ".truck{opacity:0;animation:truck %.1fs infinite}@keyframes truck{0%%,%s{opacity:0;transform:translateY(0);"
           "animation-timing-function:cubic-bezier(.45,0,.55,1)}%s{opacity:1}%s{opacity:1;transform:translateY(%.1fpx)}"
           "%s,100%%{opacity:0;transform:translateY(%.1fpx)}}"
           % (T, pct(t1 + 0.3, T), pct(t1 + 0.7, T), pct(T - 1.6, T), L, pct(T - 1.2, T), L)]
    r_ring = 27
    for i, (ny, g) in enumerate(nodes):
        tr = reach(ny)
        if g.get("logo"):
            defs.append('<clipPath id="lc%d"><circle cx="%d" cy="%d" r="19"/></clipPath>' % (i, SX, ny))
            uri = raster(g["logo"])
            node = ('<circle cx="%d" cy="%d" r="22" fill="#FFFFFF" stroke="%s"/>%s'
                    '<image x="%d" y="%d" width="38" height="38" href="%s" xlink:href="%s" clip-path="url(#lc%d)" '
                    'preserveAspectRatio="xMidYMid slice"/>'
                    % (SX, ny, p["border"], text(SX, ny + 4.5, g["initials"], "sans", 13, 600, "#0F1729",
                                                 anchor="middle"), SX - 19, ny - 19, uri, uri, i))
        else:
            node = ('<circle cx="%d" cy="%d" r="22" fill="%s" stroke="%s"/>%s'
                    % (SX, ny, p["card"], p["border"], licon(g["icon"], SX - 11, ny - 11, 22, p["primary"])))
        spine.append('<g class="n%d">%s</g>' % (i, node))
        half = math.pi * r_ring
        for sweep in (1, 0):
            spine.append('<path class="ring%d" d="M%d %dA%d %d 0 0 %d %d %d" fill="none" stroke="%s" stroke-width="1.6" '
                         'stroke-linecap="round" stroke-dasharray="%.2f %.2f"/>'
                         % (i, SX, ny - r_ring, r_ring, r_ring, sweep, SX, ny + r_ring, p["primary"], half, half + 2))
        css.append(".ring%d{animation:ring%d %.1fs infinite}@keyframes ring%d{0%%,%s{stroke-dashoffset:%.2f;opacity:1}"
                   "%s{stroke-dashoffset:0}%s{opacity:1}%s,100%%{stroke-dashoffset:0;opacity:0}}"
                   % (i, i, T, i, pct(tr, T), half, pct(tr + 0.6, T), pct(T - 1.2, T), pct(T - 0.5, T)))
        css.append(".n%d{animation:n%d %.1fs infinite}@keyframes n%d{0%%,%s{opacity:.55}%s,100%%{opacity:1}}"
                   % (i, i, T, i, pct(tr - 0.05, T), pct(tr + 0.3, T)))
    face, ecss = frame(W, H, R, p, fill=p["bg"], dur=14)
    css.append(ecss)
    return doc(W, H, face + "".join(spine) + "".join(body),
               "Experience: Odoo Junior Developer at MedAfrica Logistics (full-time since Aug 2026, intern Jan to "
               "Jul 2026); State Engineer, MIAGE, EMSI 2025; Odoo Junior Developer, final-year project at AKWA Group "
               "(Mar to Sep 2025); intern at Afriquia Gaz Maroc (Aug 2023).",
               "".join(css), "".join(defs))


# ── 7. Tech stack: a strip of marks, then the tiles ────────────────────────
STRIP = [("SiOdoo", "Odoo", "#C26FB1"), ("SiPython", "Python", "#4B8BBE"), ("SiPostgresql", "PostgreSQL", "#6E9FE0"),
         ("SiXml", "XML · QWeb", "#F5A15B"), ("SiJavascript", "JavaScript", "#F7DF1E"),
         ("SiTypescript", "TypeScript", "#3178C6"), ("SiReact", "React", "#61DAFB"), ("SiAngular", "Angular", "#DD0031"),
         ("SiDjango", "Django", "#44B78B"), ("SiSpringboot", "Spring Boot", "#6DB33F"), ("SiOpenjdk", "Java", "#ED8B00"),
         ("SiCplusplus", "C/C++", "#A8B9CC"), ("SiPrestashop", "PrestaShop", "#DF0067"), ("SiSupabase", "Supabase", "#3ECF8E"),
         ("SiVite", "Vite", "#646CFF"), ("SiTailwindcss", "Tailwind", "#38BDF8"), ("SiGit", "Git", "#F05032"),
         ("SiLinux", "Linux", "#FCC624"), ("SiJira", "Jira", "#2684FF")]
COLORS = {"odoo": "#C26FB1", "odooorm": "#C26FB1", "owl": "#C26FB1", "qweb": "#C26FB1", "python": "#4B8BBE",
          "postgresql": "#6E9FE0", "sqlserver": "#CC2927", "oracle": "#F80000", "javascript": "#F7DF1E",
          "react": "#61DAFB", "angular": "#DD0031", "django": "#44B78B", "java": "#ED8B00", "springboot": "#6DB33F",
          "c": "#A8B9CC", "xmlviews": "#F5A15B", "xmlrpc": "#F5A15B", "restjson": "#22D3EE", "prestashop": "#DF0067",
          "graphhopperapi": "#5CB85C", "jira": "#2684FF", "git": "#F05032", "linux": "#FCC624",
          "windowsserver": "#0078D4"}
TILES = [
    ("puzzle", "Python Odoo Development", ["Odoo 17/18", "Python", "Odoo ORM", "XML Views", "QWeb", "OWL"], None),
    ("boxes", "Odoo Apps", ["Inventory", "Purchase", "Sales", "Accounting", "HR", "Attendances", "Fleet", "CRM",
                            "Helpdesk", "eCommerce", "Custom Apps"], "#C26FB1"),
    ("plug", "Integration & APIs", ["XML-RPC", "REST / JSON", "PrestaShop", "GraphHopper API"], None),
    ("code-xml", "Languages & Frameworks", ["Python", "Java", "Spring Boot", "Django", "JavaScript", "React",
                                            "Angular", "C/C++"], None),
    ("database", "Databases", ["PostgreSQL", "SQL Server", "Oracle"], None),
    ("truck", "Logistics & Domain", ["Route Optimization (MILP)", "Order & Delivery Workflows", "Stock & Transfers",
                                     "Process Automation"], None),
    ("wrench", "Tools & Methodologies", ["Git", "Linux", "Windows Server", "Jira", "Agile/Scrum", "UML", "Merise"], None),
]
# two tiles a row (as tile indexes), then the last one as a slim full-width bar
BENTO_ROWS = [(0, 1), (3, 6), (2, 5)]
BAR = 4


def icon_color(c, p):
    """Brand marks keep their colour, but the palest ones darken a little on paper."""
    return c if p["name"] == "dark" or lum(c) < 0.65 else mix(c, "#111827", 0.28)


def chip_layout(items, maxw, tint):
    """Flow chips into rows; returns [(x, y, w, label, dot)] and the height."""
    out, x, y = [], 0, 0
    for s in items:
        dot = COLORS.get(re.sub(r"[^a-z]", "", s.lower())) or tint
        w = 10 + (12 if dot else 0) + width(s, "sans", 12, 400) + 10
        if x and x + w > maxw:
            x, y = 0, y + 32
        out.append((x, y, w, s, dot))
        x += w + 6
    return out, y + 26


def chips_svg(chips, x0, y0, p):
    g = []
    for cx_, cy_, cw_, s, dot in chips:
        X, Y = x0 + cx_, y0 + cy_
        if dot:
            bc = brand(dot, p)
            g.append('<rect x="%.2f" y="%.2f" width="%.2f" height="26" rx="6" fill="%s" fill-opacity=".12" '
                     'stroke="%s" stroke-opacity=".32"/>' % (X, Y, cw_, bc, bc))
            g.append('<circle cx="%.2f" cy="%.2f" r="3" fill="%s"/>' % (X + 13, Y + 13, bc))
            g.append(text(X + 22, Y + 17.5, s, "sans", 12, 400, p["muted"]))
        else:
            g.append('<rect x="%.2f" y="%.2f" width="%.2f" height="26" rx="6" fill="%s" fill-opacity=".035" '
                     'stroke="%s" stroke-opacity=".08"/>' % (X, Y, cw_, p["fg"], p["fg"]))
            g.append(text(X + 10, Y + 17.5, s, "sans", 12, 400, p["muted"]))
    return "".join(g)


def tile_head(x, y, w, ti, p):
    icon, ttl, items, _ = TILES[ti]
    tw = width(ttl, "sans", 15, 600)
    cnt = "%d skills" % len(items)
    assert 58 + tw + 16 + len(cnt) * 11 * MONO_RATIO + 18 <= w, ttl
    return ('<rect x="%.2f" y="%.2f" width="30" height="30" rx="8" fill="%s" fill-opacity=".1" stroke="%s" '
            'stroke-opacity=".3"/>' % (x + 18, y + 18, p["primary"], p["primary"]) +
            licon(icon, x + 25, y + 25, 16, p["primary"]) +
            text(x + 58, y + 38, ttl, "sans", 15, 600, p["fg"]) +
            text(x + w - 18, y + 37, cnt, "mono", 11, 400, p["subtle"], anchor="end")), tw


def stack(p):
    W, PAD, gap = 880, 24, 12
    # strip of marks, scrolling
    items, x = [], 0
    for ic, label, col in STRIP:
        lw = width(label, "sans", 13.5, 500)
        items.append((x, ic, label, icon_color(col, p)))
        x += 20 + 8 + lw + 30
    span = x
    row = "".join(bicon(ic, x0, 22, 20, col) + text(x0 + 28, 37, label, "sans", 13.5, 500, p["muted"])
                  for x0, ic, label, col in items)
    strip_h = 64
    defs = ['<g id="strip">%s</g>' % row,
            '<linearGradient id="edgefade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<mask id="sm"><rect x="1" y="0" width="%d" height="%d" fill="url(#edgefade)"/></mask>' % (W - 2, strip_h)]
    colw = (W - 2 * PAD - gap) / 2
    y = strip_h + PAD
    tiles = []
    lead = "Custom modules, ORM, views and OWL on Odoo 17/18."
    for row_tiles in BENTO_ROWS:
        lays = []
        for ti in row_tiles:
            chips, ch = chip_layout(TILES[ti][2], colw - 36, TILES[ti][3])
            top = 96 if ti == 0 else 66
            lays.append((ti, chips, top, top + ch + 20))
        h = max(l[3] for l in lays)
        for k, (ti, chips, top, _) in enumerate(lays):
            x = PAD + k * (colw + gap)
            head, _ = tile_head(x, y, colw, ti, p)
            g = ['<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="14" fill="%s" stroke="%s"/>'
                 % (x, y, colw, h, p["card"], p["border"]), head]
            if ti == 0:
                assert width(lead, "sans", 13.5) < colw - 36
                g.append(text(x + 18, y + 78, lead, "sans", 13.5, 400, p["muted"]))
            g.append(chips_svg(chips, x + 18, y + top, p))
            tiles.append("".join(g))
        y += h + gap
    # the last group as a slim bar: title, then its chips on the same line
    bw = W - 2 * PAD
    head, tw = tile_head(PAD, y, bw, BAR, p)
    chips, ch = chip_layout(TILES[BAR][2], bw, TILES[BAR][3])
    assert ch == 26, "the bar's chips must fit on one line"
    tiles.append('<rect x="%.2f" y="%.2f" width="%.2f" height="66" rx="14" fill="%s" stroke="%s"/>%s%s'
                 % (PAD, y, bw, p["card"], p["border"], head, chips_svg(chips, PAD + 58 + tw + 24, y + 20, p)))
    H = int(y + 66 + PAD)
    css = []
    for n, t in enumerate(tiles):
        tiles[n] = '<g class="t" style="animation-delay:%.2fs">%s</g>' % (0.15 + n * 0.09, t)
    face, ecss = frame(W, H, 20, p, fill=p["bg"], dur=15)
    css.append(ecss)
    css.append(".t{animation:tin .8s cubic-bezier(.22,1,.36,1) backwards}"
               "@keyframes tin{from{opacity:0;transform:translateY(10px)}}"
               ".marq{animation:marq %.1fs linear infinite}@keyframes marq{to{transform:translateX(-%.2fpx)}}"
               % (span / 26, span))
    body = [face,
            '<g mask="url(#sm)"><g class="marq">%s</g></g>'
            % "".join('<use href="#strip" xlink:href="#strip" x="%.2f"/>' % (k * span) for k in range(3)),
            '<line x1="1" y1="%d" x2="%d" y2="%d" stroke="%s"/>' % (strip_h, W - 1, strip_h, p["border"])]
    body += tiles
    return doc(W, H, "".join(body), "Tech stack: Odoo 17/18, Python, Odoo ORM, XML views, QWeb, OWL; Odoo apps; "
               "XML-RPC, REST/JSON, PrestaShop, GraphHopper; Java, Spring Boot, Django, JavaScript, React, Angular, "
               "C/C++; PostgreSQL, SQL Server, Oracle; route optimization (MILP); Git, Linux, Jira, Agile/Scrum.",
               "".join(css), "".join(defs))


# ── 8. Issuer marks for the certificates ───────────────────────────────────
CERTS = [("odoo", "SiOdoo", "#714B67", "Odoo Functional Certification", "Odoo, sample certificate"),
         ("claude-api", "SiAnthropic", "#D97757", "Building with the Claude API", "Anthropic Academy, and 9 more"),
         ("python", "SiCoursera", "#0056D2", "Python for Everybody", "University of Michigan · Coursera"),
         ("react-native", "SiMeta", "#0866FF", "Meta React Native", "Meta · Coursera"),
         ("advanced-react", "SiMeta", "#0866FF", "Advanced React", "Meta · Coursera"),
         ("soft-skills", None, "#0E7490", "21st Century Soft Skills", "Honoris Online Academy · BCdiploma")]


def cert(p, i, sym, color, ttl, by):
    """One certificate: the issuer's mark on its own colour, the title and
    who issued it. The README links the card to the certificate."""
    W, H, R, S = 416, 84, 16, 44
    face, css = frame(W, H, R, p, fill=p["bg"], dur=9, delay=i * 1.5)
    ty = (H - S) / 2
    mark = (bicon(sym, 31, ty + 11, 22, "#FFFFFF") if sym else licon("award", 31, ty + 11, 22, "#FFFFFF"))
    tx = 20 + S + 16
    assert tx + width(ttl, "sans", 16, 600) <= W - 52, ttl
    assert tx + width(by, "sans", 13) <= W - 52, by
    body = [face,
            '<rect x="20" y="%s" width="%d" height="%d" rx="12" fill="%s"/>' % (ty, S, S, color),
            mark,
            text(tx, 37.5, ttl, "sans", 16, 600, p["fg"]),
            text(tx, 58.5, by, "sans", 13, 400, p["muted"]),
            licon("arrow-up-right", W - 20 - 14, (H - 14) / 2, 14, p["subtle"])]
    return doc(W, H, "".join(body), ttl, css)


# ── 9. Footer ──────────────────────────────────────────────────────────────
def footer(p):
    W, H, R = 880, 250, 20
    d = p["name"] == "dark"
    word = "< EDDAKHOUCHE />"
    size = 50
    ww = len(word) * size * MONO_RATIO
    wx = (W - ww) / 2
    defs = ['<radialGradient id="rglow"><stop offset="0" stop-color="%s" stop-opacity=".6"/><stop offset="1" '
            'stop-color="%s" stop-opacity="0"/></radialGradient>' % (p["primary"], p["primary"]),
            '<clipPath id="fc"><rect width="%d" height="%d" rx="%d"/></clipPath>' % (W, H, R),
            '<radialGradient id="fa"><stop offset="0" stop-color="#20D3EE" stop-opacity="%s"/>'
            '<stop offset="1" stop-color="#20D3EE" stop-opacity="0"/></radialGradient>' % (".18" if d else ".1"),
            '<linearGradient id="wg" x1="0" x2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
            '</linearGradient>' % (p["primary"], "#20D3EE" if d else "#0891B2"),
            # a band of light that crosses the wordmark, then rests
            ('<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="%.1f" y1="0" x2="%.1f" y2="0">'
             '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" '
             'stop-opacity="%s"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
             '<animateTransform attributeName="gradientTransform" type="translate" values="-200 0;%.1f 0;%.1f 0" '
             'keyTimes="0;.6;1" dur="6s" repeatCount="indefinite"/></linearGradient>'
             % (wx, wx + 160, ".85" if d else ".7", ww + 200, ww + 200)),
            '<filter id="wglow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>']
    face, ecss = frame(W, H, R, p, fill="none", dur=12)
    route = "M-20 196 C 180 150, 300 230, 460 190 S 760 150, 900 200"
    body = ['<g clip-path="url(#fc)"><rect width="%d" height="%d" fill="%s"/>' % (W, H, p["bg"]),
            '<ellipse class="breathe" cx="440" cy="150" rx="420" ry="150" fill="url(#fa)"/>',
            '<path d="%s" fill="none" stroke="%s" stroke-opacity=".35" stroke-dasharray="2 7" stroke-linecap="round"/>'
            % (route, p["primary"]),
            '<circle r="13" fill="url(#rglow)"><animateMotion dur="9s" repeatCount="indefinite" path="%s"/></circle>'
            '<circle r="4" fill="%s"><animateMotion dur="9s" repeatCount="indefinite" path="%s"/></circle></g>'
            % (route, p["primary"], route),
            face,
            '<text x="440" y="62" text-anchor="middle" font-family="%s" font-size="32" font-weight="500" '
            'letter-spacing="-.6" fill="%s">Let\'s work together<tspan fill="%s">.</tspan></text>'
            % (SERIF, p["fg"], p["primary"]),
            text(440, 90, "A question, an opportunity? Send me a message and I'll get back to you quickly.",
                 "sans", 14.5, 400, p["muted"], anchor="middle"),
            '<g class="glowp">%s</g>' % text(wx, 160, word, "mono", size, 700, p["primary"],
                                             extra='filter="url(#wglow)" fill-opacity=".55"'),
            text(wx, 160, word, "mono", size, 700, "url(#wg)"),
            text(wx, 160, word, "mono", size, 700, "url(#shine)"),
            text(440, 226, "Odoo Python Developer  ·  Casablanca, Morocco", "mono", 11.5, 400, p["subtle"],
                 anchor="middle")]
    css = (ecss + ".glowp{animation:gp 4s ease-in-out infinite}@keyframes gp{50%{opacity:.35}}"
           ".breathe{transform-box:fill-box;transform-origin:center;animation:br 8s ease-in-out infinite}"
           "@keyframes br{50%{transform:scale(1.08);opacity:.7}}")
    return doc(W, H, "".join(body), "Let's work together. Yassir Eddakhouche, Odoo Python Developer, Casablanca, "
               "Morocco.", css, "".join(defs))


# ── build ──────────────────────────────────────────────────────────────────
def save(name, svg):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    return len(svg)


def main():
    sizes = {}
    for p in THEMES:
        n = p["name"]
        sizes["header-%s.svg" % n] = save("header-%s.svg" % n, header(p))
        sizes["stats-%s.svg" % n] = save("stats-%s.svg" % n, stats(p))
        sizes["about-%s.svg" % n] = save("about-%s.svg" % n, about(p))
        sizes["timeline-%s.svg" % n] = save("timeline-%s.svg" % n, timeline(p))
        sizes["stack-%s.svg" % n] = save("stack-%s.svg" % n, stack(p))
        sizes["footer-%s.svg" % n] = save("footer-%s.svg" % n, footer(p))
        for i, (key, icon, label) in enumerate(BUTTONS):
            sizes["btn-%s-%s.svg" % (key, n)] = save("btn-%s-%s.svg" % (key, n), button(p, icon, label, i * 1.75))
        for i, (key, sym, col, ttl, by) in enumerate(CERTS):
            sizes["cert-%s-%s.svg" % (key, n)] = save("cert-%s-%s.svg" % (key, n), cert(p, i, sym, col, ttl, by))
        for key, idx, label, ttl, sub in TITLES:
            sizes["title-%s-%s.svg" % (key, n)] = save("title-%s-%s.svg" % (key, n), title(p, idx, label, ttl, sub))
    for kind in ("live", "code"):
        sizes["pill-%s.svg" % kind] = save("pill-%s.svg" % kind, pill(kind))
    for k in sorted(sizes):
        print("%-34s %7.1f kB" % (k, sizes[k] / 1024))


if __name__ == "__main__":
    main()
