"""Builds the profile README images into ../ (assets/).

Every word is shaped with HarfBuzz and written as outlines, so the images need
no fonts at view time and look the same everywhere. Motion plays once and stops.
"""
from __future__ import annotations

import glob
import io
import math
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


SERIF = Family("@fontsource/instrument-serif/files/*latin*-400-normal.woff2")
ITALIC = Family("@fontsource/instrument-serif/files/*latin*-400-italic.woff2")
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
    """The seal: ラジュ (Raju) reversed out of vermilion, edges worn like a real stamp."""
    pad = size * 0.11
    glyph = (size - 2 * pad) / 3.05
    kana = vtext(MINCHO, "ラジュ", x + size / 2, y + pad + glyph * 0.02, glyph, PAPER, gap=glyph * 0.02)
    return (
        f'<g{extra}><g filter="url(#worn)">'
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size * .09}" fill="{SHU}"/>{kana}</g></g>'
    )


WORN = (
    '<filter id="worn" x="-5%" y="-5%" width="110%" height="110%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7" result="n"/>'
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="1.6"/></filter>'
)


def enso(cx, cy, r) -> str:
    """One brush circle. A crescent between two off-centre circles gives the stroke its
    swelling width; a dashed mask reveals it once, the way the brush travelled."""
    dx, dy, thin = r * 0.045, -r * 0.035, r * 0.115
    ri = r - thin
    shape = (
        f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"
        f"M{cx + dx - ri} {cy + dy}a{ri} {ri} 0 1 1 {2 * ri} 0a{ri} {ri} 0 1 1 {-2 * ri} 0Z"
    )
    rm = r - thin / 2
    a0, sweep = math.radians(118), math.radians(336)  # starts lower-left, leaves the circle open
    pts = [(cx + rm * math.cos(a0 + sweep * t / 48), cy + rm * math.sin(a0 + sweep * t / 48)) for t in range(49)]
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return (
        '<defs><filter id="bristle" x="-10%" y="-10%" width="120%" height="120%">'
        '<feTurbulence type="fractalNoise" baseFrequency=".02 .3" numOctaves="2" seed="11" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="3.2"/></filter>'
        f'<mask id="reveal" maskUnits="userSpaceOnUse" x="{cx - r - 12}" y="{cy - r - 12}" width="{2 * r + 24}" height="{2 * r + 24}">'
        f'<path class="brush" d="{path}" pathLength="1" fill="none" stroke="#fff" stroke-width="{thin * 2.6:.1f}" stroke-linecap="round"/>'
        "</mask></defs>"
        f'<g mask="url(#reveal)"><path d="{shape}" fill="{INK}" fill-rule="evenodd" filter="url(#bristle)"/></g>'
    )


# ───────────────────────────── content ─────────────────────────────

NAME = "Lourdu Raju"
ROLE = "SENIOR AI ENGINEER"
PLACE = "BENGALURU"
TAGLINE = ["Vision models that are fast,", "honest and boring to run."]
STATS = [("40M", "readings in production"), ("91%", "live accuracy, up from 79%"), ("9×", "faster p50, 1,415 to 156 ms")]
KANJI = "鍛錬"  # tanren: to forge and to temper; Musashi's word for training

LEDGER_LABEL = "METER-READING OCR IN PRODUCTION"
LEDGER = [
    ("Live accuracy", "91%", "from 79%"),
    ("Latency, p50", "156 ms", "from 1,415 ms"),
    ("Classifier compute", "3.3 ms", "from 309.5 ms"),
    ("Throughput", "321 img/s", "from 19 img/s"),
]

SECTIONS = [("work", "一", "Selected work"), ("building", "二", "Also building"),
            ("notes", "三", "Field notes"), ("path", "四", "Path")]

LINKS = [("portfolio", "globe-simple", "Portfolio"), ("linkedin", "linkedin-logo", "LinkedIn"),
         ("email", "envelope-simple", "Email"), ("kaggle", "chart-line-up", "Kaggle")]

QUOTE_JA = "身をあさく思、世をふかく思ふ"
QUOTE_EN = "Think lightly of yourself and deeply of the world."
QUOTE_BY = "MIYAMOTO MUSASHI · DOKKŌDŌ, 1645"


def hero() -> str:
    h, x0 = 430, 52
    cx, cy, r = 624, 170, 104
    b = [f"<defs>{WORN}</defs>"]
    b.append(f'<rect x="{x0}" y="62" width="7" height="7" fill="{SHU}" class="rise"/>')
    b.append(text(SANS_B, f"{ROLE}  ·  {PLACE}", x0 + 18, 70.5, 12.5, SOFT, track=2.2,
                  extra=' class="rise"'))
    b.append(text(SERIF, NAME, x0 - 4, 168, 92, extra=' class="rise" style="animation-delay:.15s"'))
    for i, line in enumerate(TAGLINE):
        b.append(text(ITALIC, line, x0, 218 + 34 * i, 28, SOFT, extra=' class="rise" style="animation-delay:.35s"'))
    b.append(enso(cx, cy, r))
    b.append(hanko(cx + r * 0.52, cy + r * 0.50, 46, ' class="press" style="animation-delay:2.5s"'))
    b.append(vtext(MINCHO, KANJI, 778, 60, 19, INK, gap=5, extra=' class="rise" style="animation-delay:2.2s"'))
    b.append(f'<rect x="777.5" y="113" width="1" height="42" fill="{SHU}" class="rise" style="animation-delay:2.2s"/>')
    b.append(hairline(x0, 322, W - x0, delay=0.7))
    col = (W - 2 * x0) / 3
    for i, (num, label) in enumerate(STATS):
        x = x0 + col * i
        d = f' class="rise" style="animation-delay:{1.1 + .15 * i:.2f}s"'
        b.append(f"<g{d}>{text(SERIF, num, x, 376, 44)}{text(SANS, label, x, 399, 12.5, SOFT)}</g>")
    css = MOTION + ".brush{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.9s cubic-bezier(.5,0,.15,1) .5s forwards}"
    return svg(W, h, "".join(b), f"{NAME}, senior AI engineer", css=css)


def hero_narrow() -> str:
    """The hero for phones: same parts, stacked, sized to stay readable at 340 px."""
    w, h, x0 = 420, 520, 28
    cx, cy, r = 326, 100, 58
    b = [f"<defs>{WORN}</defs>"]
    b.append(f'<rect x="{x0}" y="41" width="7" height="7" fill="{SHU}" class="rise"/>')
    b.append(text(SANS_B, ROLE, x0 + 17, 49.5, 12, SOFT, track=2.0, extra=' class="rise"'))
    b.append(text(SANS_B, PLACE, x0 + 17, 69.5, 12, SOFT, track=2.0, extra=' class="rise"'))
    b.append(enso(cx, cy, r))
    b.append(hanko(cx + r * 0.50, cy + r * 0.46, 34, ' class="press" style="animation-delay:2.5s"'))
    b.append(text(SERIF, NAME, x0 - 3, 236, 76, extra=' class="rise" style="animation-delay:.15s"'))
    for i, line in enumerate(TAGLINE):
        b.append(text(ITALIC, line, x0, 276 + 30 * i, 25, SOFT, extra=' class="rise" style="animation-delay:.35s"'))
    b.append(hairline(x0, 338, w - x0, delay=0.7))
    for i, (num, label) in enumerate(STATS):
        y = 386 + 50 * i
        d = f' class="rise" style="animation-delay:{1.1 + .15 * i:.2f}s"'
        b.append(f"<g{d}>{text(SERIF, num, x0, y, 38)}{text(SANS, label, x0 + 96, y - 3, 14, SOFT)}</g>")
        assert x0 + 96 + measure(SANS, label, 14) < w - 12, label
    css = MOTION + ".brush{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.9s cubic-bezier(.5,0,.15,1) .5s forwards}"
    return svg(w, h, "".join(b), f"{NAME}, senior AI engineer", css=css)


def ledger_narrow() -> str:
    w, x0 = 420, 28
    b = [f'<rect x="{x0}" y="36" width="7" height="7" fill="{SHU}"/>',
         text(SANS_B, LEDGER_LABEL, x0 + 17, 44.5, 11.5, SOFT, track=1.6),
         hairline(x0, 66, w - x0, delay=0.1)]
    col = (w - 2 * x0) / 2
    for i, (label, now, was) in enumerate(LEDGER):
        x, y = x0 + col * (i % 2), 66 + 128 * (i // 2)
        value, _, unit = now.partition(" ")
        num = text(SERIF, value, x, y + 86, 52)
        if unit:
            num += text(ITALIC, unit, x + measure(SERIF, value, 52) + 6, y + 86, 21, SOFT)
        b.append(f'<g class="rise" style="animation-delay:{.3 + .14 * i:.2f}s">'
                 f"{text(SANS, label, x, y + 32, 14, SOFT)}{num}"
                 f'<rect x="{x}" y="{y + 104}" width="14" height="1.5" fill="{SHU}"/>'
                 f"{text(SANS, was, x + 22, y + 109, 14, SOFT)}</g>")
    b.append(hairline(x0, 334, w - x0, delay=0.9))
    return svg(w, 358, "".join(b), "Production results")


def closing_narrow() -> str:
    w = 420
    half = QUOTE_EN.index(" and ")
    b = [f"<defs>{WORN}</defs>",
         hairline(28, 34, w - 28, delay=0.1),
         text(MINCHO, QUOTE_JA, w / 2, 90, 22, INK, anchor="middle", track=2, extra=' class="rise" style="animation-delay:.3s"'),
         text(ITALIC, QUOTE_EN[:half], w / 2, 134, 25, SOFT, anchor="middle", extra=' class="rise" style="animation-delay:.5s"'),
         text(ITALIC, QUOTE_EN[half + 1:], w / 2, 164, 25, SOFT, anchor="middle", extra=' class="rise" style="animation-delay:.5s"'),
         text(SANS_B, QUOTE_BY, w / 2, 200, 11, SOFT, anchor="middle", track=1.8, extra=' class="rise" style="animation-delay:.7s"'),
         hanko(w / 2 - 19, 224, 38, ' class="press" style="animation-delay:1.3s"')]
    return svg(w, 292, "".join(b), "Closing words")


def ledger() -> str:
    h, x0 = 232, 52
    b = [f'<rect x="{x0}" y="46" width="7" height="7" fill="{SHU}"/>',
         text(SANS_B, LEDGER_LABEL, x0 + 18, 54.5, 12, SOFT, track=2.0),
         hairline(x0, 78, W - x0, delay=0.1)]
    col = (W - 2 * x0) / len(LEDGER)
    for i, (label, now, was) in enumerate(LEDGER):
        x = x0 + col * i
        value, _, unit = now.partition(" ")
        num = text(SERIF, value, x, 158, 52)
        if unit:
            num += text(ITALIC, unit, x + measure(SERIF, value, 52) + 7, 158, 21, SOFT)
        assert measure(SERIF, value, 52) + (measure(ITALIC, unit, 21) + 7 if unit else 0) < col - 12, now
        b.append(f'<g class="rise" style="animation-delay:{.3 + .14 * i:.2f}s">'
                 f"{text(SANS, label, x, 106, 12.5, SOFT)}{num}"
                 f'<rect x="{x}" y="176" width="14" height="1.5" fill="{SHU}"/>'
                 f"{text(SANS, was, x + 22, 181, 12.5, SOFT)}</g>")
    b.append(hairline(x0, 206, W - x0, delay=0.9))
    return svg(W, h, "".join(b), "Production results")


def header(numeral: str, title: str, dark: bool) -> str:
    ink, hair, shu = (DARK_INK, DARK_HAIR, DARK_SHU) if dark else (INK, HAIR, SHU)
    h = 60
    b = [text(MINCHO, numeral, 2, 41, 21, shu), text(SERIF, title, 38, 43, 33, ink)]
    x = 38 + measure(SERIF, title, 33) + 20
    b.append(hairline(x, 33, x + 96, hair))
    return svg(round(x + 96), h, "".join(b), title, paper=False, css="")


def button(icon_name: str, label: str, dark: bool) -> str:
    ink = DARK_INK if dark else INK
    w = round(30 + measure(SANS, label, 14) + 22)
    b = icon(icon_name, 2, 7, 20, ink) + text(SANS, label, 30, 22, 14, ink)
    return svg(w, 34, b, label, paper=False, css="")


def closing() -> str:
    h = 250
    b = [f"<defs>{WORN}</defs>",
         hairline(52, 40, W - 52, delay=0.1),
         text(MINCHO, QUOTE_JA, W / 2, 98, 23, INK, anchor="middle", track=3, extra=' class="rise" style="animation-delay:.3s"'),
         text(ITALIC, QUOTE_EN, W / 2, 140, 25, SOFT, anchor="middle", extra=' class="rise" style="animation-delay:.5s"'),
         text(SANS_B, QUOTE_BY, W / 2, 172, 10.5, SOFT, anchor="middle", track=2.0, extra=' class="rise" style="animation-delay:.7s"'),
         hanko(W / 2 - 17, 194, 34, ' class="press" style="animation-delay:1.3s"')]
    return svg(W, h, "".join(b), "Closing words")


def main() -> None:
    files = {"hero.svg": hero(), "ledger.svg": ledger(), "closing.svg": closing(),
             "hero-narrow.svg": hero_narrow(), "ledger-narrow.svg": ledger_narrow(), "closing-narrow.svg": closing_narrow()}
    for slug, numeral, title in SECTIONS:
        for mode in ("light", "dark"):
            files[f"h-{slug}-{mode}.svg"] = header(numeral, title, mode == "dark")
    for slug, icon_name, label in LINKS:
        for mode in ("light", "dark"):
            files[f"btn-{slug}-{mode}.svg"] = button(icon_name, label, mode == "dark")
    for name, data in files.items():
        (OUT / name).write_text(data, encoding="utf-8")
        print(f"{name:26s} {len(data) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
