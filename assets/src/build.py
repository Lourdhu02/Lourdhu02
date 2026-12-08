"""Builds the profile README images into ../ (assets/).

Every word is shaped with HarfBuzz and written as outlines, so the images need
no fonts at view time and look the same everywhere. Motion plays once and stops.
"""
from __future__ import annotations

import glob
import io
import math
import random
import re
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

SRC = Path(__file__).parent
OUT = SRC.parent
NM = SRC / "node_modules"

INK = "#1c1c1c"        # sumi: charcoal ink
SOFT = "#6f6c68"       # diluted ink, for labels
HAIR = "#dedbd6"       # hairlines
SHU = "#c8281e"        # shu: seal vermilion
PAPER = "#ffffff"
DARK_INK, DARK_SOFT, DARK_HAIR, DARK_SHU = "#ecebe8", "#a3a09b", "#3a3836", "#e5493d"

W = 830  # GitHub's README column


class Family:
    """A list of font files; each character uses the first file that has it."""

    def __init__(self, pattern: str):
        self.paths = sorted(glob.glob(str(NM / pattern)))
        assert self.paths, pattern
        self._loaded: list[tuple[set[int], hb.Font, int]] = []
        self._next = 0

    def _load_one(self) -> bool:
        if self._next >= len(self.paths):
            return False
        tt = TTFont(self.paths[self._next])
        self._next += 1
        tt.flavor = None
        buf = io.BytesIO()
        tt.save(buf)
        face = hb.Face(buf.getvalue())
        self._loaded.append((set(tt.getBestCmap()), hb.Font(face), face.upem))
        return True

    def font_for(self, ch: str):
        i = 0
        while True:
            if i == len(self._loaded) and not self._load_one():
                raise AssertionError(f"no glyph for {ch!r} (U+{ord(ch):04X})")
            cmap, font, upem = self._loaded[i]
            if ord(ch) in cmap:
                return font, upem
            i += 1


DISPLAY = Family("@fontsource/shippori-mincho/files/*-500-normal.woff2")
ITALIC = Family("@fontsource/cormorant-garamond/files/*latin*-500-italic.woff2")
SEAL = Family("@fontsource/shippori-mincho/files/*-800-normal.woff2")
SANS = Family("@fontsource/inter/files/inter-latin*-500-normal.woff2")
SANS_B = Family("@fontsource/inter/files/inter-latin*-600-normal.woff2")
MINCHO = Family("@fontsource/shippori-mincho/files/*-600-normal.woff2")


def _runs(fam: Family, s: str):
    out: list[list] = []
    for ch in s:
        font, upem = fam.font_for(" " if ch == " " else ch)
        if out and out[-1][0] is font:
            out[-1][2] += ch
        else:
            out.append([font, upem, ch])
    return out


def _shape(font, s, vertical=False):
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    if vertical:
        buf.direction = "ttb"
    hb.shape(font, buf, {"kern": True, "liga": True})
    return buf


def _glyph(font, gid, scale, x, y) -> str:
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    font.draw_glyph_with_pen(gid, TransformPen(pen, (scale, 0, 0, -scale, x, y)))
    return pen.getCommands()


@lru_cache(maxsize=None)
def measure(fam: Family, s: str, size: float, track: float = 0.0) -> float:
    w = 0.0
    for font, upem, run in _runs(fam, s):
        buf = _shape(font, run)
        w += sum(p.x_advance for p in buf.glyph_positions) * size / upem + track * len(run)
    return w - track


def text(fam, s, x, y, size, fill=INK, anchor="start", track=0.0, extra="") -> str:
    """One line of text as a single <path>."""
    width = measure(fam, s, size, track)
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    d = []
    for font, upem, run in _runs(fam, s):
        sc = size / upem
        buf = _shape(font, run)
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            d.append(_glyph(font, info.codepoint, sc, x + pos.x_offset * sc, y - pos.y_offset * sc))
            x += pos.x_advance * sc + track
    return f'<path d="{"".join(d)}" fill="{fill}"{extra}/>'


def vtext(fam, s, cx, top, size, fill=INK, gap=0.0, extra="") -> str:
    """Vertical Japanese text: glyphs stacked top to bottom around the column cx."""
    d, y = [], top
    for ch in s:
        font, upem = fam.font_for(ch)
        sc = size / upem
        buf = _shape(font, ch, vertical=True)
        info, pos = buf.glyph_infos[0], buf.glyph_positions[0]
        d.append(_glyph(font, info.codepoint, sc, cx + pos.x_offset * sc, y - pos.y_offset * sc))
        y += -pos.y_advance * sc + gap
    return f'<path d="{"".join(d)}" fill="{fill}"{extra}/>'


def wrap(fam, s, size, width) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and measure(fam, trial, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


def brand(slug: str, x, y, size, fill) -> str:
    """A tool's mark in one ink. Simple Icons where it has one, a Phosphor line icon otherwise."""
    f = NM / f"simple-icons/icons/{slug}.svg"
    if not f.exists():
        return icon(slug, x, y, size, fill)
    d = re.search(r'<path d="([^"]+)"', f.read_text()).group(1)
    return f'<path d="{d}" fill="{fill}" transform="translate({x} {y}) scale({size / 24})"/>'


def icon(name: str, x, y, size, fill) -> str:
    raw = (NM / f"@phosphor-icons/core/assets/light/{name}-light.svg").read_text()
    inner = re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S).group(1)
    inner = re.sub(r'<rect width="256" height="256" fill="none"\s*/>', "", inner)
    return f'<g transform="translate({x} {y}) scale({size / 256})" fill="{fill}">{inner}</g>'


MOTION = """
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes press{0%{opacity:0;transform:scale(1.25)}60%{opacity:1;transform:scale(.96)}100%{opacity:1;transform:none}}
.rise{opacity:0;animation:rise .9s cubic-bezier(.2,.7,.2,1) forwards}
.line{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.4s cubic-bezier(.6,0,.2,1) forwards}
.press{opacity:0;transform-box:fill-box;transform-origin:center;animation:press .5s cubic-bezier(.3,1.4,.5,1) forwards}
@media (prefers-reduced-motion:reduce){.rise,.press{opacity:1;animation:none}.line,.brush{stroke-dashoffset:0;animation:none}}
"""


def svg(w, h, body, title, paper=True, css=MOTION) -> str:
    bg = f'<rect width="{w}" height="{h}" fill="{PAPER}"/>' if paper else ""
    style = f"<style>{css}</style>" if css else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{title}</title>{style}{bg}{body}</svg>\n"
    )


def hairline(x1, y, x2, color=HAIR, delay=None) -> str:
    anim = f' class="line" pathLength="1" style="animation-delay:{delay}s"' if delay is not None else ""
    return f'<path d="M{x1} {y}H{x2}" stroke="{color}" stroke-width="1" fill="none"{anim}/>'


def hanko(x, y, size, extra="") -> str:
    """The seal: 道, the Way, cut white into vermilion with edges worn like a real stamp."""
    g = size * 0.70
    w = measure(SEAL, SEAL_MARK, g)
    mark = text(SEAL, SEAL_MARK, x + (size - w) / 2, y + size / 2 + g * 0.36, g, PAPER)
    inset = size * 0.075
    frame = (f'<rect x="{x + inset}" y="{y + inset}" width="{size - 2 * inset}" height="{size - 2 * inset}" '
             f'fill="none" stroke="{PAPER}" stroke-width="{size * .022:.2f}"/>')
    return (f'<g{extra}><g filter="url(#worn)">'
            f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size * .06}" fill="{SHU}"/>{frame}{mark}</g></g>')


WORN = (
    '<filter id="worn" x="-5%" y="-5%" width="110%" height="110%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".7" numOctaves="2" seed="7" result="n"/>'
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="2"/></filter>'
)


def enso(cx, cy, r, seed=4) -> str:
    """One brush circle, drawn the way a brush makes it: a loaded, heavy start, pressure
    that swells and eases, then the ink runs out and the bristles split into dry streaks.
    A dashed mask reveals it once along the path the brush took."""
    rnd = random.Random(seed)
    a0, sweep, base = math.radians(128), math.radians(338), r * 0.17

    def radius(t):  # the hand drifts inward and never quite closes the circle
        return r * (1 - 0.045 * t + 0.012 * math.sin(7 * t + 1))

    def width(t):
        load = 1 + 0.30 * math.exp(-((t / 0.07) ** 2))          # wet start
        swell = 1 + 0.16 * math.sin(math.pi * min(t / 0.75, 1)) ** 2
        fade = 1.0 if t < 0.66 else max(0.0, 1 - ((t - 0.66) / 0.26) ** 1.6)
        return base * load * swell * fade

    def pt(t, off):
        a, rr = a0 + sweep * t, radius(t) + off
        return cx + rr * math.cos(a), cy + rr * math.sin(a)

    def arc(t0, t1, off, n=40):
        return "M" + "L".join("{:.1f} {:.1f}".format(*pt(t0 + (t1 - t0) * i / n, off)) for i in range(n + 1))

    n = 160
    ts = [0.93 * i / n for i in range(n + 1)]
    outer = [pt(t, width(t) * 0.56) for t in ts]
    inner = [pt(t, -width(t) * 0.44) for t in reversed(ts)]
    body = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in outer + inner) + "Z"
    sx, sy = pt(0, width(0) * 0.06)
    head = f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{width(0) * 0.5:.1f}" fill="{INK}"/>'

    streaks, bristles = [], []
    for _ in range(11):   # paper showing through where the bristles part
        off = rnd.uniform(-0.40, 0.50) * base
        t0, t1 = rnd.uniform(0.30, 0.62), rnd.uniform(0.80, 0.93)
        dash = " ".join(f"{rnd.uniform(8, 60):.0f} {rnd.uniform(3, 22):.0f}" for _ in range(3))
        streaks.append(f'<path d="{arc(t0, t1, off)}" stroke="{PAPER}" stroke-width="{rnd.uniform(.5, 1.5):.1f}" '
                       f'stroke-dasharray="{dash}" fill="none" stroke-linecap="round"/>')
    for _ in range(13):   # single bristles carrying the last of the ink
        off = rnd.uniform(-0.42, 0.54) * base
        t0, t1 = rnd.uniform(0.60, 0.80), rnd.uniform(0.90, 1.0)
        dash = " ".join(f"{rnd.uniform(10, 50):.0f} {rnd.uniform(2, 14):.0f}" for _ in range(3))
        bristles.append(f'<path d="{arc(t0, t1, off)}" stroke="{INK}" stroke-width="{rnd.uniform(.7, 2.4):.1f}" '
                        f'stroke-dasharray="{dash}" fill="none" stroke-linecap="round"/>')
    box = f'x="{cx - r * 1.4:.0f}" y="{cy - r * 1.4:.0f}" width="{r * 2.8:.0f}" height="{r * 2.8:.0f}"'
    return (
        f'<defs><filter id="bristle" filterUnits="userSpaceOnUse" {box}>'
        '<feTurbulence type="fractalNoise" baseFrequency=".05 .09" numOctaves="3" seed="3" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="4.5"/></filter>'
        f'<mask id="reveal" maskUnits="userSpaceOnUse" {box}>'
        f'<path class="brush" d="{arc(0, 1, 0, 90)}" pathLength="1" fill="none" stroke="#fff" '
        f'stroke-width="{base * 3.2:.1f}" stroke-linecap="round"/></mask></defs>'
        f'<g mask="url(#reveal)"><g filter="url(#bristle)"><path d="{body}" fill="{INK}"/>{head}'
        f'{"".join(streaks)}{"".join(bristles)}</g></g>'
    )


BRUSH_CSS = MOTION + ".brush{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.1s cubic-bezier(.45,0,.2,1) .5s forwards}"

# ───────────────────────────── content ─────────────────────────────

NAME = "Lourdu Raju"
ROLE = "SENIOR AI ENGINEER"
PLACE = "BENGALURU"
TAGLINE = ["Vision models that are fast,", "honest and boring to run."]
STATS = [("40M", "", "readings in production"), ("91", "%", "live accuracy, up from 79%"), ("9", "×", "faster p50, 1,415 to 156 ms")]
KANJI = "鍛錬"       # tanren: to forge and to temper; Musashi's word for training
SEAL_MARK = "道"     # dō, the Way, as in Dokkōdō

# slug, label, source, title, one line, [(value, unit, label)]
CARDS = [
    ("sujanix", "IN PRODUCTION", "Sujanix", "Meter-reading OCR",
     "One photo in, one reading out, for a state electricity utility. Up to 330K requests a day on one GPU.",
     [("91", "%", "live accuracy, from 79%"), ("156", "ms", "p50 latency, from 1,415"),
      ("3.3", "ms", "classifier, from 309.5"), ("321", "img/s", "throughput, from 19")]),
    ("lannotex", "OPEN SOURCE  ·  V1.0", "Lourdhu02/Lannotex", "Lannotex",
     "A desktop tool for labelling images that stays fast on real datasets. Offline, MIT, on PyPI.",
     [("0.2", "ms", "per edit on a 200-shape image"), ("98", "ms", "to reopen a 900 MP TIFF"),
      ("300", "+", "tests, speed gated in CI")]),
    ("svtrv3", "RESEARCH AND DEVELOPMENT", "lourdu-raju/svtrv3", "SVTRv3",
     "A reader for seven-segment displays. It predicts the lamps, then cross-checks them as characters.",
     [("9", "views", "of each crop, against glare"), ("3–55", "M", "parameters, in six sizes"),
      ("2–8", "ms", "per image on a GPU")]),
]

TOOLS_LABEL = "TOOLS I SHIP WITH"
TOOLS = [
    ("Models", [("pytorch", "PyTorch"), ("onnx", "ONNX"), ("opencv", "OpenCV"), ("ultralytics", "YOLO"), ("huggingface", "Hugging Face")]),
    ("Serving", [("nvidia", "TensorRT"), ("nvidia", "Triton"), ("fastapi", "FastAPI"), ("docker", "Docker"), ("kubernetes", "Kubernetes")]),
    ("Cloud · Ops", [("cloud", "AWS"), ("dvc", "DVC"), ("mlflow", "MLflow"), ("postgresql", "PostgreSQL"), ("githubactions", "GitHub Actions")]),
    ("Code · Agents", [("python", "Python"), ("cplusplus", "C++"), ("langgraph", "LangGraph"), ("qdrant", "Qdrant"), ("linux", "Linux")]),
]

SECTIONS = [("work", "一", "Selected work"), ("tools", "二", "Tools"),
            ("building", "三", "Also building"), ("notes", "四", "Field notes")]

LINKS = [("portfolio", "globe-simple", "Portfolio"), ("linkedin", "linkedin-logo", "LinkedIn"),
         ("email", "envelope-simple", "Email"), ("kaggle", "chart-line-up", "Kaggle")]

QUOTE_JA = "身をあさく思、世をふかく思ふ"
QUOTE_EN = "Think lightly of yourself and deeply of the world."
QUOTE_BY = "MIYAMOTO MUSASHI · DOKKŌDŌ, 1645"


def kicker(x, y, label, size=12, track=2.0, extra="") -> str:
    return (f'<g{extra}><rect x="{x}" y="{y - 8.5}" width="7" height="7" fill="{SHU}"/>'
            f"{text(SANS_B, label, x + 17, y, size, SOFT, track=track)}</g>")


def number(x, y, value, unit, size) -> tuple[str, float]:
    w = measure(DISPLAY, value, size)
    out = text(DISPLAY, value, x, y, size)
    if unit:
        tight = unit in "%+×"
        fam, usize, gap = (DISPLAY, size * 0.72, 2) if tight else (ITALIC, size * 0.62, 6)
        out += text(fam, unit, x + w + gap, y, usize, INK if tight else SOFT)
        w += gap + measure(fam, unit, usize)
    return out, w


def hero(narrow=False) -> str:
    w, h, x0 = (420, 540, 28) if narrow else (W, 430, 52)
    cx, cy, r = (318, 108, 62) if narrow else (628, 170, 102)
    rise = lambda d: f' class="rise" style="animation-delay:{d}s"'
    b = [f"<defs>{WORN}</defs>", enso(cx, cy, r)]
    seal = 40 if narrow else 54
    b.append(hanko(cx + r * 0.56, cy + r * 0.40, seal, ' class="press" style="animation-delay:2.7s"'))
    if narrow:
        b.append(kicker(x0, 50, ROLE, extra=' class="rise"'))
        b.append(text(SANS_B, PLACE, x0 + 17, 70, 12, SOFT, track=2.0, extra=' class="rise"'))
        name_y, name_size, tag_y, tag_size, rule_y = 244, 58, 288, 27, 352
    else:
        b.append(kicker(x0, 71, f"{ROLE}  ·  {PLACE}", 12.5, 2.2, ' class="rise"'))
        b.append(vtext(SEAL, KANJI, 780, 58, 19, INK, gap=5, extra=rise(2.4)))
        b.append(f'<rect x="779.5" y="112" width="1" height="42" fill="{SHU}"{rise(2.4)}/>')
        name_y, name_size, tag_y, tag_size, rule_y = 164, 72, 214, 31, 322
    assert x0 + measure(DISPLAY, NAME, name_size) < (w - x0 if narrow else cx - r - 16), "name too wide"
    b.append(text(DISPLAY, NAME, x0 - 2, name_y, name_size, extra=rise(.15)))
    for i, line in enumerate(TAGLINE):
        b.append(text(ITALIC, line, x0, tag_y + (tag_size + 5) * i, tag_size, SOFT, extra=rise(.35)))
    b.append(hairline(x0, rule_y, w - x0, delay=0.7))
    col = (w - 2 * x0) / 3
    for i, (num, unit, label) in enumerate(STATS):
        d = rise(f"{1.1 + .15 * i:.2f}")
        if narrow:
            y = rule_y + 50 + 50 * i
            b.append(f"<g{d}>{number(x0, y, num, unit, 32)[0]}{text(SANS, label, x0 + 96, y - 3, 14, SOFT)}</g>")
            assert x0 + 96 + measure(SANS, label, 14) < w - 12, label
        else:
            x = x0 + col * i
            b.append(f"<g{d}>{number(x, 376, num, unit, 38)[0]}{text(SANS, label, x, 400, 12.5, SOFT)}</g>")
    return svg(w, h, "".join(b), f"{NAME}, senior AI engineer", css=BRUSH_CSS)


def card(label, source, title, line, stats, narrow=False) -> str:
    w, x0 = (420, 28) if narrow else (W, 52)
    rise = lambda d: f' class="rise" style="animation-delay:{d:.2f}s"'
    b = [kicker(x0, 50, label, 11.5 if narrow else 12, 1.8)]
    if not narrow:
        b.append(text(SANS, source, w - x0, 50, 12.5, SOFT, anchor="end"))
    b.append(text(DISPLAY, title, x0 - 1, 96, 32, extra=rise(.1)))
    size = 15 if narrow else 14.5
    lines = wrap(SANS, line, size, w - 2 * x0)
    assert narrow or len(lines) == 1, f"too long for one line: {line}"
    y = 124
    for ln in lines:
        b.append(text(SANS, ln, x0, y, size, SOFT, extra=rise(.2)))
        y += size * 1.5
    y += 2
    b.append(hairline(x0, y, w - x0, delay=0.3))
    per_row = 2 if narrow else len(stats)
    col = (w - 2 * x0) / per_row
    for i, (value, unit, lab) in enumerate(stats):
        x, yy = x0 + col * (i % per_row), y + 56 + 92 * (i // per_row)
        num, nw = number(x, yy, value, unit, 40)
        labs = wrap(SANS, lab, 12.5, col - 14)
        assert nw < col - 10 and len(labs) <= 2, (value, lab)
        lab_svg = "".join(text(SANS, l, x, yy + 23 + 16 * j, 12.5, SOFT) for j, l in enumerate(labs))
        b.append(f"<g{rise(.4 + .12 * i)}>{num}{lab_svg}</g>")
    rows = -(-len(stats) // per_row)
    h = y + 92 * rows + (34 if narrow else 20)
    b.append(hairline(x0, h - 22, w - x0, delay=0.9))
    return svg(w, round(h), "".join(b), title)


def tools(narrow=False) -> str:
    w, x0 = (420, 28) if narrow else (W, 52)
    b = [kicker(x0, 46, TOOLS_LABEL, 11.5 if narrow else 12, 1.8), hairline(x0, 68, w - x0, delay=0.1)]
    y, k = 68, 0
    for group, items in TOOLS:
        if narrow:
            b.append(text(SANS_B, group.upper(), x0, y + 30, 10.5, SOFT, track=1.6))
            col = (w - 2 * x0) / 2
            for i, (slug, name) in enumerate(items):
                x, yy = x0 + col * (i % 2), y + 62 + 34 * (i // 2)
                b.append(f'<g class="rise" style="animation-delay:{.2 + .03 * k:.2f}s">'
                         f"{brand(slug, x, yy - 15, 18, INK)}{text(SANS, name, x + 28, yy, 15, INK)}</g>")
                k += 1
            y += 62 + 34 * -(-len(items) // 2)
        else:
            lab_w = 112
            b.append(text(SANS_B, group.upper(), x0, y + 31, 10.5, SOFT, track=1.6))
            col = (w - 2 * x0 - lab_w) / len(items)
            for i, (slug, name) in enumerate(items):
                x = x0 + lab_w + col * i
                assert 26 + measure(SANS, name, 13) < col - 3, name
                b.append(f'<g class="rise" style="animation-delay:{.2 + .03 * k:.2f}s">'
                         f"{brand(slug, x, y + 17, 17, INK)}{text(SANS, name, x + 26, y + 31, 13, INK)}</g>")
                k += 1
            y += 52
        b.append(hairline(x0, y, w - x0))
    return svg(w, round(y + 26), "".join(b), "Tools")


def header(numeral: str, title: str, dark: bool) -> str:
    ink, hair, shu = (DARK_INK, DARK_HAIR, DARK_SHU) if dark else (INK, HAIR, SHU)
    b = [text(SEAL, numeral, 2, 40, 20, shu), text(DISPLAY, title, 36, 42, 27, ink)]
    x = 36 + measure(DISPLAY, title, 27) + 20
    b.append(hairline(x, 33, x + 96, hair))
    return svg(round(x + 96), 60, "".join(b), title, paper=False, css="")


def button(icon_name: str, label: str, dark: bool) -> str:
    ink = DARK_INK if dark else INK
    w = round(30 + measure(SANS, label, 14) + 22)
    b = icon(icon_name, 2, 7, 20, ink) + text(SANS, label, 30, 22, 14, ink)
    return svg(w, 34, b, label, paper=False, css="")


def closing(narrow=False) -> str:
    w, x0 = (420, 28) if narrow else (W, 52)
    rise = lambda d: f' class="rise" style="animation-delay:{d}s"'
    b = [f"<defs>{WORN}</defs>", hairline(x0, 38, w - x0, delay=0.1),
         text(MINCHO, QUOTE_JA, w / 2, 96, 22 if narrow else 24, INK, anchor="middle", track=2 if narrow else 4, extra=rise(.3))]
    half = QUOTE_EN.index(" and ")
    en = [QUOTE_EN[:half], QUOTE_EN[half + 1:]] if narrow else [QUOTE_EN]
    y = 142
    for ln in en:
        b.append(text(ITALIC, ln, w / 2, y, 28, SOFT, anchor="middle", extra=rise(.5)))
        y += 32
    b.append(text(SANS_B, QUOTE_BY, w / 2, y + 2, 10.5, SOFT, anchor="middle", track=2.0, extra=rise(.7)))
    b.append(hanko(w / 2 - 23, y + 30, 46, ' class="press" style="animation-delay:1.3s"'))
    return svg(w, round(y + 112), "".join(b), "Closing words")


def main() -> None:
    files = {}
    for narrow, tag in ((False, ""), (True, "-narrow")):
        files[f"hero{tag}.svg"] = hero(narrow)
        files[f"tools{tag}.svg"] = tools(narrow)
        files[f"closing{tag}.svg"] = closing(narrow)
        for slug, *rest in CARDS:
            files[f"card-{slug}{tag}.svg"] = card(*rest, narrow=narrow)
    for slug, numeral, title in SECTIONS:
        for mode in ("light", "dark"):
            files[f"h-{slug}-{mode}.svg"] = header(numeral, title, mode == "dark")
    for slug, icon_name, label in LINKS:
        for mode in ("light", "dark"):
            files[f"btn-{slug}-{mode}.svg"] = button(icon_name, label, mode == "dark")
    for old in OUT.glob("*.svg"):
        old.unlink()
    for name, data in files.items():
        (OUT / name).write_text(data, encoding="utf-8")
        print(f"{name:26s} {len(data) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
