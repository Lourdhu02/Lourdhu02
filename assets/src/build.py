"""Builds the profile README images into ../ (assets/).

Every word is shaped with HarfBuzz and written as outlines, so the images need
no fonts at view time and look the same everywhere. Motion plays once and stops.
"""
from __future__ import annotations

import datetime
import glob
import io
import json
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


GLYPHS: dict[tuple[int, int], tuple[str, str]] = {}   # outlines used by the image being built


def _ref(font, gid) -> str | None:
    """Each glyph outline is stored once per image and placed with <use>."""
    key = (id(font), gid)
    if key not in GLYPHS:
        pen = SVGPathPen(None, ntos=lambda v: str(round(v)))
        font.draw_glyph_with_pen(gid, TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        n, name = len(GLYPHS), ""
        while True:
            name = "abcdefghijklmnopqrstuvwxyz"[n % 26] + name
            n = n // 26 - 1
            if n < 0:
                break
        GLYPHS[key] = (f"g{name}", pen.getCommands())
    name, d = GLYPHS[key]
    return name if d else None


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


@lru_cache(maxsize=None)
def measure(fam: Family, s: str, size: float, track: float = 0.0) -> float:
    w = 0.0
    for font, upem, run in _runs(fam, s):
        buf = _shape(font, run)
        w += sum(p.x_advance for p in buf.glyph_positions) * size / upem + track * len(run)
    return w - track


def text(fam, s, x, y, size, fill=INK, anchor="start", track=0.0, extra="") -> str:
    """One line of text, as outlines."""
    width = measure(fam, s, size, track)
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for font, upem, run in _runs(fam, s):
        sc, ux, uses = size / upem, 0.0, []
        buf = _shape(font, run)
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            ref = _ref(font, info.codepoint)
            if ref:
                gy = f' y="{-pos.y_offset}"' if pos.y_offset else ""
                uses.append(f'<use href="#{ref}" x="{round(ux + pos.x_offset)}"{gy}/>')
            ux += pos.x_advance + track / sc
        out.append(f'<g transform="translate({_n(x)} {_n(y)}) scale({sc:.5f})">{"".join(uses)}</g>')
        x += ux * sc
    return f'<g fill="{fill}"{extra}>{"".join(out)}</g>'


def vtext(fam, s, cx, top, size, fill=INK, gap=0.0, extra="") -> str:
    """Vertical Japanese text: glyphs stacked top to bottom around the column cx."""
    out, y = [], top
    for ch in s:
        font, upem = fam.font_for(ch)
        sc = size / upem
        buf = _shape(font, ch, vertical=True)
        info, pos = buf.glyph_infos[0], buf.glyph_positions[0]
        out.append(f'<use href="#{_ref(font, info.codepoint)}" '
                   f'transform="translate({_n(cx + pos.x_offset * sc)} {_n(y - pos.y_offset * sc)}) scale({sc:.5f})"/>')
        y += -pos.y_advance * sc + gap
    return f'<g fill="{fill}"{extra}>{"".join(out)}</g>'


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
    glyphs = "".join(f'<path id="{name}" d="{d}"/>' for name, d in GLYPHS.values() if d)
    GLYPHS.clear()
    body = f"<defs>{glyphs}</defs>{body}"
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
STATS = [("40M", "", "readings in production"), ("91", "%", "live accuracy, up from 79%"),
         ("9", "×", "faster p50, 1,415 to 156 ms"), ("330K", "", "requests on the busiest day")]
KANJI = "鍛錬"       # tanren: to forge and to temper; Musashi's word for training
SEAL_MARK = "道"     # dō, the Way, as in Dokkōdō

# slug, label, source, title, one line, [(value, unit, label)], [(icon, point)]
CARDS = [
    ("sujanix", "IN PRODUCTION", "Sujanix", "Meter-reading OCR",
     "One photo in, one reading out, for a state electricity utility. I own the platform end to end.",
     [("91", "%", "live accuracy, from 79%"), ("156", "ms", "p50 latency, from 1,415"),
      ("3.3", "ms", "classifier, from 309.5"), ("321", "img/s", "throughput, from 19")],
     [("cpu", "Nine TensorRT FP16 engines on Triton, all on one NVIDIA L4."),
      ("git-fork", "A canary router with a hash split. Any error or 3 s timeout falls back to serverless."),
      ("gauge", "One L4 sustains 181 img/s at p95 340 ms, 12.6× the production peak."),
      ("database", "An on-disk spool retries S3 and DynamoDB until every request is archived."),
      ("seal-check", "Releases record git SHA, data version and config. ONNX parity checked to 1.2e-5."),
      ("package", "Container image 4.43 GB to 2.2 GB. SVTRv2 training 80 to 305 img/s.")]),
    ("lannotex", "OPEN SOURCE  ·  V1.0", "Lourdhu02/Lannotex", "Lannotex",
     "A desktop tool for labelling images that stays fast on real datasets. Offline, MIT, on PyPI.",
     [("0.2", "ms", "per edit, 200-shape image"), ("98", "ms", "to reopen a 900 MP TIFF"),
      ("13.8", "ms", "to save, from 4,986"), ("300", "+", "tests, speed gated in CI")],
     [("bounding-box", "Boxes, polygons and classes, with every shortcut remappable."),
      ("export", "Exports YOLO, COCO, Pascal VOC, LabelMe and CSV, and imports them."),
      ("clock-counter-clockwise", "A recovery draft within 250 ms. Undo history survives a crash."),
      ("hard-drives", "One SQLite file per dataset. No account, no telemetry."),
      ("users-three", "Team review over LAN, with per-reviewer tokens and an audit history."),
      ("terminal-window", "Headless export, import and analyze, built for CI.")]),
    ("svtrv3", "RESEARCH AND DEVELOPMENT", "lourdu-raju/svtrv3", "SVTRv3",
     "A reader for seven-segment meter displays, from training to export in one package.",
     [("9", "views", "of each crop, against glare"), ("3–55", "M", "parameters"),
      ("2–8", "ms", "per image on a GPU"), ("6", "sizes", "nano to xlarge")],
     [("lightbulb", "A Lamp-CTC head reads a digit as seven lamps."),
      ("check-circle", "A character head cross-checks every reading."),
      ("selection-all", "Nine views per crop, fused by a learned gate."),
      ("target", "A calibration report gives the confidence needed for 90 to 99% accuracy."),
      ("terminal-window", "One CLI to check, train, validate, predict, benchmark and export."),
      ("shield-check", "The architecture is frozen by a test, and runs resume exactly.")]),
]

NOTES_LABEL = "WHAT PRODUCTION TAUGHT ME"
NOTES = [
    ("bug", "The decoder that ate digits",
     "A release fell to 64.2% exact match. The CTC decoder kept its repeat check across blank frames, so 4777.1 came out as 47.1. One line brought it back to 84.0%, and tests now pin it."),
    ("chart-bar", "The cliff",
     "Throughput dropped as load rose. One classifier was still on ONNX Runtime. On TensorRT its compute went from 309.5 ms to 3.3 ms."),
    ("database", "The missing 475",
     "Fire-and-forget archiving lost 475 objects under burst load. A disk spool now retries S3 and DynamoDB until every write lands."),
    ("magnifying-glass", "The wrong suspect",
     "At 181 img/s the GPU sat near 45% while the host CPU ran at 85 to 92%. Profile before you buy hardware."),
    ("camera", "The hardest photos",
     "I retrained the reader on production crops at 96 px with re-fit resize buckets. Low-quality photos gained 8.7 points; the test set rose from 87.7% to 90.1%."),
    ("seal-check", "The gate",
     "Promotion waits on p50, p95 and p99 latency and a deterministic A/B run. Exact match went 83.4% to 87.8% on 2,950 labelled photos."),
]

SKILLS_LABEL = "WHAT I DO"
SKILLS = [
    ("eye", "Computer vision and OCR", "Detection, oriented boxes, scene-text recognition, CTC decoding, classification."),
    ("lightning", "GPU inference", "TensorRT FP16, Triton, ONNX export and parity, batching, quantization, latency budgets."),
    ("git-fork", "MLOps and release", "Data and model versioning, canary routing, A/B gates, rollback, load testing, CI."),
    ("tree-structure", "ML system design", "Serving topology, capacity planning, fallbacks, cost, monitoring, failure modes."),
    ("brain", "LLM engineering", "Transformers from scratch, LoRA, DPO, KV cache, speculative decoding, evals."),
    ("magnifying-glass", "RAG and search", "Hybrid BM25 and dense retrieval, rank fusion, cross-encoder reranking, cited answers."),
    ("robot", "AI agents", "LangGraph orchestration, tool use, MCP, long-term memory, sandboxed execution."),
    ("database", "Data and training", "Annotation tooling, dataset audits, mixed precision, torch.compile, reproducible runs."),
]

TOOLS_LABEL = "TOOLS I SHIP WITH"
TOOLS = [
    ("Models", [("pytorch", "PyTorch"), ("onnx", "ONNX"), ("opencv", "OpenCV"), ("ultralytics", "YOLO"), ("huggingface", "Hugging Face")]),
    ("Serving", [("nvidia", "TensorRT"), ("nvidia", "Triton"), ("fastapi", "FastAPI"), ("nginx", "NGINX"), ("docker", "Docker")]),
    ("Cloud", [("cloud", "AWS"), ("kubernetes", "Kubernetes"), ("postgresql", "PostgreSQL"), ("redis", "Redis"), ("linux", "Linux")]),
    ("MLOps", [("dvc", "DVC"), ("mlflow", "MLflow"), ("weightsandbiases", "W&B"), ("git", "Git"), ("githubactions", "GitHub Actions")]),
    ("LLMs", [("langgraph", "LangGraph"), ("langchain", "LangChain"), ("ollama", "Ollama"), ("qdrant", "Qdrant"), ("scikitlearn", "scikit-learn")]),
    ("Code", [("python", "Python"), ("cplusplus", "C++"), ("typescript", "TypeScript"), ("gnubash", "Bash"), ("numpy", "NumPy")]),
]

BUILDING_LABEL = "OPEN SOURCE, COURSES AND WRITING"
BUILDING = [
    ("file-magnifying-glass", "FinSentinelAI", "Local RAG over financial documents: BM25 and dense search, rank fusion, page-level sources."),
    ("brain", "ECHOME", "An agent with episodic, semantic and procedural memory, judged by a three-way ablation."),
    ("stack", "Achilles", "The modern LLM stack from scratch in 17 tested labs, autograd to FlashAttention in Triton."),
    ("tree-structure", "ML systems design", "A 15-module course: data platforms, training, serving, RAG, monitoring and cost."),
    ("function", "Machine learning from scratch", "Theory first. Derive the math, then build it in NumPy, up to Transformers."),
    ("terminal-window", "Building on Claude", "A ten-module course on the API, tool use, agents, MCP and evals."),
    ("scroll", "No Final Save", "A paper on identity and control in machines that never shut down."),
    ("rocket-launch", "Spacedrift", "The ML services studio I founded: computer vision, OCR and data annotation."),
]

PATH_LABEL = "CAREER"
PATH = [
    ("2026 – now", "Senior AI engineer", "Sujanix", "Meter-reading OCR: models, TensorRT, Triton, production."),
    ("2024 – 2025", "Founder", "Spacedrift", "ML builds, data annotation and research support."),
    ("2024", "Data science intern", "Brainovision", "Forecasting with GBM ensembles, +15% accuracy."),
]
CREDENTIALS = ["Kaggle Notebooks Expert", "Machine Learning Specialization, DeepLearning.AI and Stanford",
               "Data Science with Python, NPTEL and IIT Madras"]

RULES_LABEL = "SEVEN RULES"
RULES = ["Measure before you claim.", "A model isn't done until it survives production.",
         "Read the decoder before you blame the model.", "Profile before you buy hardware.",
         "Never drop data silently.", "Ship behind a canary, and keep a fallback.", "Delete more than you add."]
NUMERALS = "一二三四五六七"

SECTIONS = [("work", "一", "Selected work"), ("notes", "二", "Field notes"), ("skills", "三", "Skills"),
            ("building", "四", "Also building"), ("path", "五", "Path"), ("stats", "六", "Stats"),
            ("rules", "七", "Rules")]

LINKS = [("portfolio", "globe-simple", "Portfolio"), ("linkedin", "linkedin-logo", "LinkedIn"),
         ("email", "envelope-simple", "Email"), ("kaggle", "chart-line-up", "Kaggle")]

QUOTE_JA = "身をあさく思、世をふかく思ふ"
QUOTE_EN = "Think lightly of yourself and deeply of the world."
QUOTE_BY = "MIYAMOTO MUSASHI · DOKKŌDŌ, 1645"


def dims(narrow):
    return (420, 12) if narrow else (W, 14)


def rise(d) -> str:
    return f' class="rise" style="animation-delay:{float(d):.2f}s"'


def kicker(x, y, label, size=11.5, track=1.8, extra="") -> str:
    return (f'<g{extra}><rect x="{x}" y="{y - 8.5}" width="7" height="7" fill="{SHU}"/>'
            f"{text(SANS_B, label, x + 16, y, size, SOFT, track=track)}</g>")


def number(x, y, value, unit, size) -> tuple[str, float]:
    w = measure(DISPLAY, value, size)
    out = text(DISPLAY, value, x, y, size)
    if unit:
        tight = unit in "%+×"
        fam, usize, gap = (DISPLAY, size * 0.72, 2) if tight else (ITALIC, size * 0.62, 5)
        out += text(fam, unit, x + w + gap, y, usize, INK if tight else SOFT)
        w += gap + measure(fam, unit, usize)
    return out, w


def grid(entries, x0, y, width, cols, delay=0.3, gap=30, title_size=17, body_size=13) -> tuple[str, float]:
    """Rows of (mark, title or None, body). The mark is an icon name or a kanji numeral."""
    col = (width - gap * (cols - 1)) / cols
    out, k = [], 0
    for r in range(0, len(entries), cols):
        row_h = 0
        for c, (mark, title, body) in enumerate(entries[r:r + cols]):
            x, yy = x0 + (col + gap) * c, y
            g = []
            if mark in NUMERALS:
                g.append(text(SEAL, mark, x, yy + 16, 15, SHU))
            else:
                g.append(icon(mark, x, yy + 1, 19, INK))
            tx = x + 30
            if title:
                g.append(text(DISPLAY, title, tx, yy + 16, title_size))
                yy += title_size + 7
            for ln in wrap(SANS, body, body_size, col - 30):
                g.append(text(SANS, ln, tx, yy + 14, body_size, SOFT if title else INK))
                yy += body_size * 1.48
            row_h = max(row_h, yy - y)
            out.append(f'<g{rise(delay + .04 * k)}>{"".join(g)}</g>')
            k += 1
        y += row_h + (16 if entries[0][1] else 11)
    return "".join(out), y


def hero(narrow=False) -> str:
    w, x0 = dims(narrow)
    h = 500 if narrow else 318
    cx, cy, r = (336, 84, 58) if narrow else (676, 116, 90)
    b = [f"<defs>{WORN}</defs>", enso(cx, cy, r)]
    b.append(hanko(cx + r * 0.56, cy + r * 0.40, 40 if narrow else 52, ' class="press" style="animation-delay:2.7s"'))
    if narrow:
        b.append(kicker(x0, 26, ROLE, 12, 2.0, ' class="rise"'))
        b.append(text(SANS_B, PLACE, x0 + 16, 46, 12, SOFT, track=2.0, extra=' class="rise"'))
        name_y, name_size, tag_y, tag_size, rule_y = 196, 60, 236, 27, 290
    else:
        b.append(kicker(x0, 28, f"{ROLE}  ·  {PLACE}", 12.5, 2.2, ' class="rise"'))
        b.append(vtext(SEAL, KANJI, 806, 18, 19, INK, gap=5, extra=rise(2.4)))
        b.append(f'<rect x="805.5" y="72" width="1" height="42" fill="{SHU}"{rise(2.4)}/>')
        name_y, name_size, tag_y, tag_size, rule_y = 114, 78, 160, 31, 232
    assert x0 + measure(DISPLAY, NAME, name_size) < (w - x0 if narrow else cx - r - 14), "name too wide"
    b.append(text(DISPLAY, NAME, x0 - 2, name_y, name_size, extra=rise(.15)))
    for i, line in enumerate(TAGLINE):
        b.append(text(ITALIC, line, x0, tag_y + (tag_size + 5) * i, tag_size, SOFT, extra=rise(.35)))
    b.append(hairline(x0, rule_y, w - x0, delay=0.7))
    col = (w - 2 * x0) / len(STATS)
    for i, (num, unit, label) in enumerate(STATS):
        d = rise(1.1 + .12 * i)
        if narrow:
            y = rule_y + 44 + 46 * i
            b.append(f"<g{d}>{number(x0, y, num, unit, 32)[0]}{text(SANS, label, x0 + 104, y - 3, 14, SOFT)}</g>")
            assert x0 + 104 + measure(SANS, label, 14) < w - 10, label
        else:
            x = x0 + col * i
            assert measure(SANS, label, 12.5) < col - 8, label
            b.append(f"<g{d}>{number(x, rule_y + 46, num, unit, 36)[0]}{text(SANS, label, x, rule_y + 68, 12.5, SOFT)}</g>")
    return svg(w, h, "".join(b), f"{NAME}, senior AI engineer", css=BRUSH_CSS)


def card(label, source, title, line, stats, points, narrow=False) -> str:
    w, x0 = dims(narrow)
    b = [kicker(x0, 22, label)]
    if not narrow:
        b.append(text(SANS, source, w - x0, 22, 12.5, SOFT, anchor="end"))
    b.append(text(DISPLAY, title, x0 - 1, 60, 30, extra=rise(.1)))
    size, y = (14.5 if narrow else 14), 83
    lines = wrap(SANS, line, size, w - 2 * x0)
    assert narrow or len(lines) == 1, f"too long for one line: {line}"
    for ln in lines:
        b.append(text(SANS, ln, x0, y, size, SOFT, extra=rise(.2)))
        y += size * 1.5
    y -= 4
    b.append(hairline(x0, y, w - x0, delay=0.3))
    per_row = 2 if narrow else len(stats)
    col = (w - 2 * x0) / per_row
    for i, (value, unit, lab) in enumerate(stats):
        x, yy = x0 + col * (i % per_row), y + 44 + 72 * (i // per_row)
        num, nw = number(x, yy, value, unit, 36)
        assert nw < col - 8 and measure(SANS, lab, 12.5) < col - 6, (value, lab)
        b.append(f"<g{rise(.4 + .1 * i)}>{num}{text(SANS, lab, x, yy + 22, 12.5, SOFT)}</g>")
    y += 72 * -(-len(stats) // per_row) + 4
    b.append(hairline(x0, y, w - x0, delay=0.6))
    pts, y = grid([(i, None, t) for i, t in points], x0, y + 14, w - 2 * x0, 1 if narrow else 2, delay=0.7)
    b.append(pts)
    return svg(w, round(y + 2), "".join(b), title)


def listing(label, entries, title, narrow=False) -> str:
    w, x0 = dims(narrow)
    b = [kicker(x0, 22, label), hairline(x0, 38, w - x0, delay=0.1)]
    body, y = grid(entries, x0, 54, w - 2 * x0, 1 if narrow else 2, delay=0.2)
    b.append(body)
    return svg(w, round(y - 2), "".join(b), title)


def skills(narrow=False) -> str:
    w, x0 = dims(narrow)
    b = [kicker(x0, 22, SKILLS_LABEL), hairline(x0, 38, w - x0, delay=0.1)]
    body, y = grid(SKILLS, x0, 54, w - 2 * x0, 1 if narrow else 2, delay=0.2)
    b.append(body)
    y += 22
    b += [kicker(x0, y, TOOLS_LABEL), hairline(x0, y + 18, w - x0)]
    y, k = y + 18, 0
    for group, items in TOOLS:
        if narrow:
            b.append(text(SANS_B, group.upper(), x0, y + 28, 10.5, SOFT, track=1.6))
            col = (w - 2 * x0) / 2
            for i, (slug, name) in enumerate(items):
                x, yy = x0 + col * (i % 2), y + 58 + 32 * (i // 2)
                b.append(f"<g{rise(.5 + .02 * k)}>{brand(slug, x, yy - 15, 18, INK)}{text(SANS, name, x + 28, yy, 15, INK)}</g>")
                k += 1
            y += 58 + 32 * -(-len(items) // 2)
        else:
            lab_w = 96
            b.append(text(SANS_B, group.upper(), x0, y + 27, 10.5, SOFT, track=1.6))
            col = (w - 2 * x0 - lab_w) / len(items)
            for i, (slug, name) in enumerate(items):
                x = x0 + lab_w + col * i
                assert 26 + measure(SANS, name, 13.5) < col - 4, name
                b.append(f"<g{rise(.5 + .02 * k)}>{brand(slug, x, y + 13, 17, INK)}{text(SANS, name, x + 26, y + 27, 13.5, INK)}</g>")
                k += 1
            y += 43
        b.append(hairline(x0, y, w - x0))
    return svg(w, round(y + 2), "".join(b), "Skills and tools")


def path(narrow=False) -> str:
    w, x0 = dims(narrow)
    b = [kicker(x0, 22, PATH_LABEL), hairline(x0, 38, w - x0, delay=0.1)]
    y = 38
    for i, (when, role, where, what) in enumerate(PATH):
        g = [text(DISPLAY, when, x0, y + 31, 19)]
        if narrow:
            g.append(text(SANS_B, f"{role}, {where}", x0, y + 56, 14))
            yy = y + 60
            for ln in wrap(SANS, what, 13, w - 2 * x0):
                g.append(text(SANS, ln, x0, yy + 16, 13, SOFT))
                yy += 19
            y = yy + 14
        else:
            g.append(text(SANS_B, role, x0 + 150, y + 29, 14))
            g.append(text(SANS, where, x0 + 150 + measure(SANS_B, role, 14) + 10, y + 29, 14, SHU))
            end = x0 + 150 + measure(SANS_B, role, 14) + 10 + measure(SANS, where, 14)
            assert end + 20 < w - x0 - measure(SANS, what, 13), what
            g.append(text(SANS, what, w - x0, y + 29, 13, SOFT, anchor="end"))
            y += 48
        b.append(f'<g{rise(.2 + .1 * i)}>{"".join(g)}</g>')
        b.append(hairline(x0, y, w - x0))
    creds = [(("graduation-cap", None, c)) for c in CREDENTIALS]
    body, y = grid(creds, x0, y + 16, w - 2 * x0, 1, delay=0.5)
    b.append(body)
    return svg(w, round(y - 4), "".join(b), "Career")


def rules(narrow=False) -> str:
    """The seven rules, then Musashi's line and the seal: the page's last word."""
    w, x0 = dims(narrow)
    b = [f"<defs>{WORN}</defs>", kicker(x0, 22, RULES_LABEL), hairline(x0, 38, w - x0, delay=0.1)]
    entries = [(NUMERALS[i], None, r) for i, r in enumerate(RULES)]
    body, y = grid(entries, x0, 54, w - 2 * x0, 1 if narrow else 2, delay=0.2, body_size=14.5)
    b += [body, hairline(x0, y + 2, w - x0)]
    y += 48
    b.append(text(MINCHO, QUOTE_JA, w / 2, y, 22 if narrow else 24, INK, anchor="middle", track=2 if narrow else 4, extra=rise(.6)))
    half = QUOTE_EN.index(" and ")
    y += 44
    for ln in ([QUOTE_EN[:half], QUOTE_EN[half + 1:]] if narrow else [QUOTE_EN]):
        b.append(text(ITALIC, ln, w / 2, y, 28, SOFT, anchor="middle", extra=rise(.8)))
        y += 32
    b.append(text(SANS_B, QUOTE_BY, w / 2, y, 10.5, SOFT, anchor="middle", track=2.0, extra=rise(1.0)))
    b.append(hanko(w / 2 - 23, y + 24, 46, ' class="press" style="animation-delay:1.5s"'))
    return svg(w, round(y + 84), "".join(b), "Seven rules")


def _streaks(days) -> tuple[int, int]:
    longest = current = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    for _, n in reversed(days[:-1] if days and not days[-1][1] else days):  # today may still be empty
        if not n:
            break
        current += 1
    return longest, current


def stat_row(items, x0, y, width, per_row, size=34, delay=0.3) -> tuple[str, float]:
    col, out = width / per_row, []
    for i, (value, unit, label) in enumerate(items):
        x, yy = x0 + col * (i % per_row), y + size + 8 + (size + 38) * (i // per_row)
        num, nw = number(x, yy, value, unit, size)
        assert nw < col - 6 and measure(SANS, label, 12.5) < col - 4, (value, label)
        out.append(f"<g{rise(delay + .08 * i)}>{num}{text(SANS, label, x, yy + 21, 12.5, SOFT)}</g>")
    return "".join(out), y + (size + 38) * -(-len(items) // per_row)


def stats(data, narrow=False) -> str:
    """GitHub in numbers, from stats.json. The calendar and the year's figures appear once
    the workflow has fetched them; before that the panel shows the account totals only."""
    w, x0 = dims(narrow)
    width = w - 2 * x0
    fmt = lambda n: f"{n:,}"
    when = datetime.date.fromisoformat(data["updated"]).strftime("%-d %b %Y")
    b = [kicker(x0, 22, "GITHUB, LAST 12 MONTHS" if data.get("year") else "GITHUB IN NUMBERS"), text(SANS, f"updated {when}", w - x0, 22, 12.5, SOFT, anchor="end"),
         hairline(x0, 38, w - x0, delay=0.1)]
    year = data.get("year")
    totals = [(fmt(data["repos"]), "", "public repos"), (fmt(data["stars"]), "", "stars earned"),
              (fmt(data["forks"]), "", "forks"), (fmt(data["followers"]), "", "followers")]
    if year:
        totals = [(fmt(year["total"]), "", "contributions"), (fmt(year["commits"]), "", "commits"),
                  (fmt(year["prs"]), "", "pull requests")] + totals[:2] + totals[3:]
    row, y = stat_row(totals, x0, 38, width, 2 if narrow else len(totals))
    b += [row, hairline(x0, y, w - x0, delay=0.5)]

    if year:
        days = year["days"]
        weeks_shown = 26 if narrow else 53
        first = datetime.date.fromisoformat(days[0][0])
        offset = (first.weekday() + 1) % 7                      # weeks start on Sunday
        cells = [None] * offset + days
        weeks = [cells[i:i + 7] for i in range(0, len(cells), 7)][-weeks_shown:]
        active = sorted(n for _, n in days if n)
        peak = active[-1] if active else 0
        q = lambda f: active[min(len(active) - 1, int(len(active) * f))] if active else 0
        cuts = (q(.25), q(.5), q(.75))
        step = width / len(weeks)
        size = min(step - 3, 12)
        b.append(text(SANS_B, "CONTRIBUTIONS, LAST " + ("6" if narrow else "12") + " MONTHS", x0, y + 26, 10.5, SOFT, track=1.6))
        gy, month, sq = y + 54, None, []
        for i, week in enumerate(weeks):
            x = x0 + i * step
            head = next(d for d in week if d)
            m = datetime.date.fromisoformat(head[0])
            if m.month != month and i < len(weeks) - 2:
                if month is not None or m.day <= 7:
                    b.append(text(SANS, m.strftime("%b"), x, gy - 8, 10.5, SOFT))
                month = m.month
            for j, d in enumerate(week):
                if not d:
                    continue
                n = d[1]
                fill, op = (HAIR, .55) if not n else (SHU, 1) if n == peak else (INK, .22 + .26 * sum(n > c for c in cuts))
                sq.append(f'<rect x="{x:.1f}" y="{gy + j * (size + 3):.1f}" width="{size:.1f}" height="{size:.1f}" '
                          f'rx="1.5" fill="{fill}" opacity="{op:.2f}"/>')
        b.append(f'<g{rise(.6)}>{"".join(sq)}</g>')
        y = gy + 7 * (size + 3) + 8
        b.append(hairline(x0, y, w - x0))
        longest, current = _streaks(days)
        best = max(days, key=lambda d: d[1])
        by_weekday = [0] * 7
        for d, n in days:
            by_weekday[datetime.date.fromisoformat(d).weekday()] += n
        weekday = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][by_weekday.index(max(by_weekday))]
        deep = [(str(longest), "days", "longest streak"), (str(current), "days", "current streak"),
                (str(len(active)), "days", "active"), (f"{year['total'] / max(len(days), 1):.1f}", "", "a day, average"),
                (str(best[1]), "", "busiest day, " + datetime.date.fromisoformat(best[0]).strftime("%-d %b")),
                (weekday, "", "busiest weekday")]
        row, y = stat_row(deep, x0, y, width, 2 if narrow else len(deep), size=26, delay=0.7)
        b += [row, hairline(x0, y, w - x0)]

    # languages and top repositories
    shades = [INK, "#55524f", "#8d8a86", "#bcb9b4", HAIR]
    langs, total = data["languages"], sum(n for _, n in data["languages"]) or 1
    half = width if narrow else (width - 40) / 2

    def languages(x, y):
        out = [text(SANS_B, f"LANGUAGES, BY {data['languages_basis'].upper()}", x, y + 26, 10.5, SOFT, track=1.6)]
        bx = x
        for (name, n), shade in zip(langs, shades):
            seg = half * n / total
            out.append(f'<rect x="{bx:.1f}" y="{y + 40}" width="{max(seg - 2, 1):.1f}" height="8" fill="{shade}"/>')
            bx += seg
        yy = y + 76
        for (name, n), shade in zip(langs, shades):
            out.append(f'<rect x="{x}" y="{yy - 10}" width="10" height="10" fill="{shade}"/>')
            out.append(text(SANS, name, x + 20, yy, 13.5))
            out.append(text(SANS, f"{100 * n / total:.0f}%", x + half, yy, 13.5, SOFT, anchor="end"))
            yy += 26
        return "".join(out), yy - 8

    def top(x, y):
        out = [text(SANS_B, "MOST STARRED", x, y + 26, 10.5, SOFT, track=1.6)]
        yy = y + 58
        for i, (name, n) in enumerate(data["top"]):
            out.append(text(SANS, name, x, yy, 13.5))
            cw = measure(SANS, str(n), 13.5)
            out.append(text(SANS, str(n), x + half, yy, 13.5, SOFT, anchor="end"))
            out.append(icon("star", x + half - cw - 20, yy - 13, 15, SHU if i == 0 else SOFT))
            out.append(hairline(x, yy + 9, x + half))
            yy += 28
        return "".join(out), yy - 18

    lang_svg, y1 = languages(x0, y)
    if narrow:
        top_svg, y2 = top(x0, y1 + 6)
    else:
        top_svg, y2 = top(x0 + half + 40, y)
    b += [f"<g{rise(.9)}>{lang_svg}</g>", f"<g{rise(1.0)}>{top_svg}</g>"]
    return svg(w, round(max(y1, y2) + 4), "".join(b), "GitHub in numbers")


def header(numeral: str, title: str, dark: bool) -> str:
    ink, hair, shu = (DARK_INK, DARK_HAIR, DARK_SHU) if dark else (INK, HAIR, SHU)
    b = [text(SEAL, numeral, 2, 32, 19, shu), text(DISPLAY, title, 34, 34, 25, ink)]
    x = 34 + measure(DISPLAY, title, 25) + 18
    b.append(hairline(x, 26, x + 90, hair))
    return svg(round(x + 90), 44, "".join(b), title, paper=False, css="")


def button(icon_name: str, label: str, dark: bool) -> str:
    ink = DARK_INK if dark else INK
    w = round(30 + measure(SANS, label, 14) + 22)
    b = icon(icon_name, 2, 7, 20, ink) + text(SANS, label, 30, 22, 14, ink)
    return svg(w, 34, b, label, paper=False, css="")


def main() -> None:
    data = json.loads((SRC / "stats.json").read_text())
    files = {}
    for narrow, tag in ((False, ""), (True, "-narrow")):
        files[f"hero{tag}.svg"] = hero(narrow)
        for slug, *rest in CARDS:
            files[f"card-{slug}{tag}.svg"] = card(*rest, narrow=narrow)
        files[f"notes{tag}.svg"] = listing(NOTES_LABEL, NOTES, "Field notes", narrow)
        files[f"skills{tag}.svg"] = skills(narrow)
        files[f"building{tag}.svg"] = listing(BUILDING_LABEL, BUILDING, "Also building", narrow)
        files[f"path{tag}.svg"] = path(narrow)
        files[f"stats{tag}.svg"] = stats(data, narrow)
        files[f"rules{tag}.svg"] = rules(narrow)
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
