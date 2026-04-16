"""
One-time script to generate assets/architecture.png and assets/demo_*.png
Run from project root: python assets/generate_assets.py
"""

import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(__file__))


# ─── 1. Architecture diagram ────────────────────────────────────────────────

def make_arch():
    fig, ax = plt.subplots(figsize=(10, 13))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 13)
    ax.axis("off")
    fig.patch.set_facecolor("#0d1117")

    # colour palette
    C_BG   = "#0d1117"
    C_BOX  = "#161b22"
    C_BOR  = "#30363d"
    C_BLUE = "#58a6ff"
    C_GRN  = "#3fb950"
    C_YLW  = "#d29922"
    C_RED  = "#f85149"
    C_TXT  = "#e6edf3"
    C_SUB  = "#8b949e"

    def box(x, y, w, h, label, sublabel="", color=C_BLUE, bg=C_BOX):
        rect = FancyBboxPatch((x, y), w, h,
                              boxstyle="round,pad=0.08",
                              facecolor=bg, edgecolor=color, linewidth=1.5)
        ax.add_patch(rect)
        ax.text(x + w/2, y + h/2 + (0.15 if sublabel else 0),
                label, ha="center", va="center",
                fontsize=9.5, fontweight="bold", color=C_TXT)
        if sublabel:
            ax.text(x + w/2, y + h/2 - 0.22,
                    sublabel, ha="center", va="center",
                    fontsize=7.5, color=C_SUB)

    def arrow(x1, y1, x2, y2, color=C_SUB):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=color,
                                   lw=1.4, mutation_scale=14))

    def label(x, y, txt, color=C_SUB, size=7.5):
        ax.text(x, y, txt, ha="center", va="center",
                fontsize=size, color=color, style="italic")

    # Title
    ax.text(5, 12.5, "AI Music Advisor — System Architecture",
            ha="center", va="center", fontsize=13,
            fontweight="bold", color=C_TXT)

    # ── boxes (x, y, w, h) ──
    box(2.5, 11.1, 5.0, 0.85, "User Input (CLI)",
        '"I need calm study music…"', color=C_GRN)
    arrow(5, 11.1, 5, 10.65)

    box(2.5, 9.8, 5.0, 0.85, "Guardrails",
        "length check · character filtering", color=C_YLW)
    arrow(5, 9.8, 5, 9.35)

    box(2.5, 8.5, 5.0, 0.85, "STEP 1 — PARSE (Claude)",
        "extract_music_preferences  →  tool_use JSON", color=C_BLUE)
    arrow(5, 8.5, 5, 8.05)

    box(2.5, 7.2, 5.0, 0.85, "STEP 2 — RETRIEVE",
        "Content-based scoring · 25-song catalog  →  top-5", color=C_BLUE)
    arrow(5, 7.2, 5, 6.75)

    box(2.5, 5.9, 5.0, 0.85, "STEP 3 — GENERATE (Claude)",
        "Natural language reply · prompt caching", color=C_BLUE)
    arrow(5, 5.9, 5, 5.45)

    box(2.5, 4.6, 5.0, 0.85, "Structured Output (CLI)",
        "Preferences · Ranked songs · Advisor reply", color=C_GRN)
    arrow(5, 4.6, 5, 4.15)

    box(2.5, 3.3, 5.0, 0.85, "Logging  (logs/advisor.log)",
        "Timestamps · Confidence · Every pipeline step", color=C_RED)

    # Side annotations
    label(1.2, 9.22, "validated input", color=C_YLW)
    label(1.2, 7.87, "structured JSON\n(genre/mood/energy)", color=C_BLUE)
    label(8.8, 7.87, "top-5 songs\n+ scores", color=C_BLUE)
    label(1.2, 6.57, "retrieved songs\n+ preferences", color=C_BLUE)

    plt.tight_layout(pad=0)
    fig.savefig(os.path.join(OUT, "architecture.png"),
                dpi=150, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)
    print("  ✓  architecture.png")


# ─── 2. Terminal screenshot helper ──────────────────────────────────────────

BG   = (13,  17,  23)   # #0d1117
FG   = (230, 237, 243)  # #e6edf3
DIM  = (139, 148, 158)  # #8b949e
GRN  = ( 63, 185,  80)  # #3fb950
BLU  = ( 88, 166, 255)  # #58a6ff
YLW  = (210, 153,  34)  # #d29922
SEP  = ( 48,  54,  61)  # #30363d

FONT_SIZE = 16
PAD       = 28
LINE_H    = 22


def _colour(line: str):
    """Very simple colouring based on line content."""
    s = line.strip()
    if s.startswith("You:"):           return GRN
    if s.startswith("─"):              return SEP
    if s.startswith("Advisor says"):   return BLU
    if s.startswith("Extracted"):      return BLU
    if s.startswith("Top"):            return BLU
    if any(s.startswith(k) for k in ("Genre", "Mood", "Energy",
                                     "Acoustic", "Confidence", "Reasoning")):
        return YLW
    if s and s[0].isdigit() and ". " in s[:4]:
        return FG
    if s.startswith("Score:"):         return DIM
    return FG


def make_screenshot(lines: list[str], filename: str, title: str = ""):
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", FONT_SIZE)
        font_bold = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", FONT_SIZE)
    except Exception:
        font = ImageFont.load_default()
        font_bold = font

    title_h = LINE_H + 6 if title else 0
    h = PAD * 2 + len(lines) * LINE_H + title_h
    w = 780
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)

    # title bar
    if title:
        draw.rectangle([(0, 0), (w, LINE_H + 6)], fill=(22, 27, 34))
        draw.text((PAD, 3), title, fill=DIM, font=font)

    y = PAD + title_h
    for line in lines:
        colour = _colour(line)
        draw.text((PAD, y), line, fill=colour, font=font)
        y += LINE_H

    img.save(os.path.join(OUT, filename))
    print(f"  ✓  {filename}")


# ─── 3. Sample interactions ─────────────────────────────────────────────────

DEMO1 = """\
You: I need calm study music, something acoustic and low-energy

────────────────────────────────────────────────────────
  Extracted preferences
────────────────────────────────────────────────────────
  Genre     : lofi
  Mood      : chill
  Energy    : 0.35
  Acoustic  : yes
  Confidence: 95%
  Reasoning : "calm, quiet, studying" → lofi/chill; "acoustic" explicit; low-energy → 0.35

────────────────────────────────────────────────────────
  Top 5 songs retrieved
────────────────────────────────────────────────────────
  1. Library Rain — Paper Lanterns
     Score: 4.46  |  genre match (+2.0); mood match (+1.0); energy sim (0.96); acoustic (+0.5)
  2. Midnight Coding — LoRoom
     Score: 4.43  |  genre match (+2.0); mood match (+1.0); energy sim (0.93); acoustic (+0.5)
  3. Foggy Campus — The Still Hour
     Score: 4.38  |  genre match (+2.0); mood match (+1.0); energy sim (0.88); acoustic (+0.5)
  4. Soft Pages — Inkwell
     Score: 4.30  |  genre match (+2.0); mood match (+1.0); energy sim (0.80); acoustic (+0.5)
  5. Rain Loop — Cloudtype
     Score: 4.20  |  genre match (+2.0); mood match (+1.0); energy sim (0.70); acoustic (+0.5)

────────────────────────────────────────────────────────
  Advisor says
────────────────────────────────────────────────────────
  Sounds like you need a focused, peaceful atmosphere for your study session!
  I'd start you off with "Library Rain" by Paper Lanterns — a soft, acoustic
  lofi track at a gentle 72 BPM that's practically designed for long reading
  sessions. "Midnight Coding" by LoRoom is another excellent choice if you
  want something slightly more rhythmic but still completely unobtrusive.\
""".splitlines()

DEMO2 = """\
You: High energy workout music, nothing mellow or acoustic please

────────────────────────────────────────────────────────
  Extracted preferences
────────────────────────────────────────────────────────
  Genre     : electronic
  Mood      : intense
  Energy    : 0.92
  Acoustic  : no
  Confidence: 88%
  Reasoning : "high energy workout" → intense/electronic; "nothing acoustic" → likes_acoustic=False

────────────────────────────────────────────────────────
  Top 5 songs retrieved
────────────────────────────────────────────────────────
  1. Pulse Drop — Circuit Breaker
     Score: 3.96  |  mood match (+1.0); energy sim (0.96); non-acoustic match (+0.5)
  2. Iron Will — Steel Tide
     Score: 3.89  |  mood match (+1.0); energy sim (0.89); non-acoustic match (+0.5)
  3. Neon Jungle — Prism City
     Score: 3.82  |  mood match (+1.0); energy sim (0.82); non-acoustic match (+0.5)
  4. Overdrive — Machine Ghost
     Score: 3.74  |  mood match (+1.0); energy sim (0.74); non-acoustic match (+0.5)
  5. Surge — Volt Engine
     Score: 3.65  |  mood match (+1.0); energy sim (0.65); non-acoustic match (+0.5)

────────────────────────────────────────────────────────
  Advisor says
────────────────────────────────────────────────────────
  Let's get that workout fueled! "Pulse Drop" by Circuit Breaker is your
  go-to — a relentless 140 BPM electronic track with near-maximum energy
  and a danceability score of 0.91. For variety, "Iron Will" by Steel Tide
  brings brutal metal intensity at 168 BPM if you want to mix it up.\
""".splitlines()

DEMO3 = """\
You: Folk or acoustic songs that are a little sad — feeling nostalgic tonight

────────────────────────────────────────────────────────
  Extracted preferences
────────────────────────────────────────────────────────
  Genre     : folk
  Mood      : sad
  Energy    : 0.30
  Acoustic  : yes
  Confidence: 92%
  Reasoning : "folk or acoustic" → folk, likes_acoustic=True; "sad, nostalgic" → sad mood; low energy

────────────────────────────────────────────────────────
  Top 5 songs retrieved
────────────────────────────────────────────────────────
  1. Hollow Roads — Blue Pine
     Score: 4.69  |  genre match (+2.0); mood match (+1.0); energy sim (0.99); acoustic (+0.5)
  2. Last Train Home — Blue Pine
     Score: 4.61  |  genre match (+2.0); mood match (+1.0); energy sim (0.91); acoustic (+0.5)
  3. Slow Burn — Indigo Parade
     Score: 3.85  |  mood match (+1.0); energy sim (0.95); acoustic (+0.5)
  4. Dusk Letters — Hollow Oak
     Score: 3.72  |  genre match (+2.0); mood match (+1.0); energy sim (0.72)
  5. Fading Maps — River Tone
     Score: 3.60  |  mood match (+1.0); energy sim (0.80); acoustic (+0.5)

────────────────────────────────────────────────────────
  Advisor says
────────────────────────────────────────────────────────
  For a nostalgic, reflective evening, "Hollow Roads" by Blue Pine is
  exactly what you're looking for — a gentle folk track with rich acoustic
  texture and a quietly melancholic feel. "Last Train Home" carries the
  same emotional weight and would make a perfect companion track.\
""".splitlines()


if __name__ == "__main__":
    print("Generating assets...")
    make_arch()
    make_screenshot(DEMO1, "demo_study.png",   "AI Music Advisor — Study Session")
    make_screenshot(DEMO2, "demo_workout.png", "AI Music Advisor — Workout Session")
    make_screenshot(DEMO3, "demo_nostalgic.png","AI Music Advisor — Nostalgic Evening")
    print("Done.")
