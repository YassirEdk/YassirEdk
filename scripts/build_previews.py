#!/usr/bin/env python3
"""Build the project previews of the profile README: each project's screen
recording from the portfolio, sped up into a short loop and framed as a
browser window, saved as animated WebP (or still WebP when a project only has
a screenshot).

    python scripts/build_previews.py [slug ...]

Needs ffmpeg (FFMPEG, or on PATH) and the portfolio checkout (PORTFOLIO).
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "projects")
PORTFOLIO = os.environ.get("PORTFOLIO", r"C:\Users\USER\Desktop\Portfolios\Portfolio\Eddakhouche-prtfl")
VIDEOS = os.path.join(PORTFOLIO, "src", "assets", "videos")
STILLS = os.path.join(PORTFOLIO, "public", "projects")
SG = os.path.join(PORTFOLIO, "src", "assets", "fonts", "space-grotesk-latin.woff2")


def ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        hits = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg-*\bin\ffmpeg.exe"))
        exe = hits[0] if hits else None
    if not exe:
        sys.exit("ffmpeg not found: set FFMPEG")
    return exe


# slug, source, address bar, width, (start, seconds of source, speed) or None for a still
PROJECTS = [
    ("noria", "noria.mp4", "nor-ia.com/noria", 840, (0.0, 15.0, 2.0)),
    ("auria", "auria.mp4", "auria-trading.com", 560, (0.0, 12.4, 1.75)),
    ("rim-fethi", "rim-fethi.mp4", "rim-fethi.vercel.app", 560, (0.0, 15.0, 2.0)),
    ("offhours", "offhours.mp4", "offhours-ten.vercel.app", 560, (0.0, 14.0, 2.0)),
    ("prodbymed-portfolio", "prodbymed-portfolio.mp4", "prodbymed.com/portfolio", 560, (0.0, 14.0, 2.0)),
    ("yassir-cars", "yassir-cars.mp4", "yassir-cars.vercel.app", 560, (0.0, 14.0, 2.0)),
    ("alouane", "alouane.mp4", "alouane.vercel.app", 560, (0.0, 14.0, 2.0)),
    ("cardfolio", "cardfolio.webp", "card-folio-hazel.vercel.app", 560, None),
    ("prodbymed", "prodbymed.webp", "prodbymed.com", 560, None),
    ("youtube-audit", "youtube-audit.webp", "audit-youtube.vercel.app", 560, None),
]
FPS = 10
ASPECT = 660 / 1280          # the recordings' viewport, without the browser's own bar
CHROME, DOT, PILL, URL_FG, EDGE, GLOW = "#182035", "#3A465E", "#0F1729", "#919EB6", "#2A344B", (32, 211, 238)


def font(px, weight):
    f = ImageFont.truetype(SG, px)
    f.set_variation_by_axes([weight])
    return f


def window(W, url):
    """The browser window around a frame: (chrome layer, mask, video box)."""
    s = W / 560
    bar, r = round(28 * s), round(12 * s)
    vh = round(W * ASPECT)
    H = bar + vh
    chrome = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(chrome)
    d.rectangle((0, 0, W, bar), fill=CHROME)
    for k in range(3):
        cx, cy, rr = round((15 + 12 * k) * s), bar / 2, 4.2 * s
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=DOT)
    f = font(round(11.5 * s), 500)
    tw = d.textlength(url, font=f)
    pw, ph = max(tw + 34 * s, W * 0.36), round(18 * s)
    px, py = (W - pw) / 2, (bar - ph) / 2
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=ph / 2, fill=PILL)
    d.text((W / 2, bar / 2 + 0.5 * s), url, font=f, fill=URL_FG, anchor="mm")
    d.line((0, bar - 1, W, bar - 1), fill=EDGE, width=1)
    # rounded window, drawn at 4x and brought down so the corners are smooth
    big = Image.new("L", (W * 4, H * 4), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, W * 4 - 1, H * 4 - 1), radius=r * 4, fill=255)
    mask = big.resize((W, H), Image.LANCZOS)
    ring = Image.new("L", (W * 4, H * 4), 0)
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, W * 4 - 1, H * 4 - 1), radius=r * 4, outline=255, width=4)
    border = ring.resize((W, H), Image.LANCZOS)
    return chrome, mask, border, (0, bar, W, H)


def compose(frame, chrome, mask, border, box, progress=None):
    W, H = chrome.size
    x0, y0, x1, y1 = box
    out = chrome.copy()
    out.paste(cover(frame, x1 - x0, y1 - y0), (x0, y0))
    if progress is not None:
        # the playback line along the bottom, as on the portfolio's video cards
        d = ImageDraw.Draw(out)
        h = max(2, round(H / 160))
        d.rectangle((0, H - h, round(W * progress), H), fill=GLOW + (255,))
    edge = Image.new("RGBA", (W, H), EDGE)
    out = Image.composite(edge, out, border)
    out.putalpha(ImageChops.multiply(out.getchannel("A"), mask))
    return out


def cover(im, w, h):
    """Scale to the window's width and keep the top of the page."""
    im = im.convert("RGB")
    nh = round(im.height * w / im.width)
    im = im.resize((w, nh), Image.LANCZOS)
    if nh < h:
        im = im.resize((round(im.width * h / nh), h), Image.LANCZOS)
        left = (im.width - w) // 2
        return im.crop((left, 0, left + w, h))
    return im.crop((0, 0, w, h))


def build(slug, src, url, W, clip, ff):
    chrome, mask, border, box = window(W, url)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, slug + ".webp")
    if clip is None:
        im = compose(Image.open(os.path.join(STILLS, src)), chrome, mask, border, box)
        im.save(out, "WEBP", quality=84, method=6)
        return out, 1
    start, secs, speed = clip
    tmp = tempfile.mkdtemp()
    try:
        # crop the recording to the viewport, from the top (alouane was taken in a taller window)
        vf = "crop=iw:min(ih\\,round(iw*%f)):0:0,setpts=PTS/%s,fps=%d" % (ASPECT, speed, FPS)
        subprocess.run([ff, "-v", "error", "-y", "-ss", str(start), "-t", str(secs), "-i", os.path.join(VIDEOS, src),
                        "-vf", vf, os.path.join(tmp, "%04d.png")], check=True)
        files = sorted(glob.glob(os.path.join(tmp, "*.png")))
        frames = [Image.open(f).convert("RGB") for f in files]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # ease the jump back to the top: the last frames fade into the first
    n, k = len(frames), 6
    for i in range(1, k + 1):
        frames[n - k - 1 + i] = Image.blend(frames[n - k - 1 + i], frames[0], i / (k + 1))
    shots = [compose(f, chrome, mask, border, box, (i + 1) / n) for i, f in enumerate(frames)]
    shots[0].save(out, "WEBP", save_all=True, append_images=shots[1:], duration=1000 // FPS, loop=0,
                  quality=60, method=6, allow_mixed=False)
    return out, n


def main():
    ff = ffmpeg()
    only = set(sys.argv[1:])
    for slug, src, url, W, clip in PROJECTS:
        if only and slug not in only:
            continue
        out, n = build(slug, src, url, W, clip, ff)
        im = Image.open(out)
        print("%-22s %4d x %-4d %3d frames %7.0f kB" % (slug, im.width, im.height, n, os.path.getsize(out) / 1024))


if __name__ == "__main__":
    main()
