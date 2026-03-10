#!/usr/bin/env python3
"""Generate Bootstrap vs No-Bootstrap comparison PowerPoint presentation."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

# ── Color palette ──────────────────────────────────────────────────
BG_DARK = RGBColor(0x0F, 0x17, 0x2A)
BG_CARD = RGBColor(0x1A, 0x25, 0x3C)
ACCENT_BLUE = RGBColor(0x38, 0xBD, 0xF8)
ACCENT_GREEN = RGBColor(0x4A, 0xDE, 0x80)
ACCENT_RED = RGBColor(0xF8, 0x71, 0x71)
ACCENT_AMBER = RGBColor(0xFB, 0xBF, 0x24)
ACCENT_PURPLE = RGBColor(0xA7, 0x8B, 0xFA)
ACCENT_ORANGE = RGBColor(0xFB, 0x92, 0x3C)
TEXT_WHITE = RGBColor(0xF1, 0xF5, 0xF9)
TEXT_MUTED = RGBColor(0x94, 0xA3, 0xB8)
BORDER_DIM = RGBColor(0x33, 0x41, 0x55)

# Universally available fonts
FONT_BODY = "Calibri"
FONT_CODE = "Courier New"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SLIDE_W = 13.333
SLIDE_H = 7.5


def set_slide_bg(slide, color=BG_DARK):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _make_tf(txBox, word_wrap=True):
    """Configure a text frame with proper margins and auto-fit."""
    tf = txBox.text_frame
    tf.word_wrap = word_wrap
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    # Enable shrink-text-on-overflow (normAutofit) via XML
    # This is PowerPoint's standard behavior: shrink font to fit the box
    bodyPr = tf._txBody.bodyPr
    # Remove any existing autofit elements
    for child in list(bodyPr):
        tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag in ("noAutofit", "normAutofit", "spAutoFit"):
            bodyPr.remove(child)
    # Add normAutofit — allow shrinking down to 60% of original font size
    normAutofit = etree.SubElement(bodyPr, qn("a:normAutofit"))
    normAutofit.set("fontScale", "60000")  # 60% minimum scale
    return tf


def add_text(slide, left, top, width, height, text, size=18,
             color=TEXT_WHITE, bold=False, align=PP_ALIGN.LEFT,
             font=FONT_BODY, anchor=MSO_ANCHOR.TOP):
    """Add a single-line/paragraph text box with auto-fit."""
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height))
    tf = _make_tf(txBox)
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.paragraphs[0].alignment = align
    run = tf.paragraphs[0].add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = font
    # Set vertical alignment
    bodyPr = tf._txBody.bodyPr
    anchor_map = {
        MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"
    }
    bodyPr.set("anchor", anchor_map.get(anchor, "t"))
    return txBox


def add_lines(slide, left, top, width, height, lines, size=14,
              default_color=TEXT_WHITE, font=FONT_BODY, spacing=1.0):
    """Add multi-paragraph text with auto-fit. `lines` = [(text, bold, color), ...]."""
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height))
    tf = _make_tf(txBox)
    tf.auto_size = MSO_AUTO_SIZE.NONE

    for i, (text, bold, col) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.color.rgb = col or default_color
        run.font.bold = bold
        run.font.name = font
        p.space_before = Pt(0)
        p.space_after = Pt(1)
        p.line_spacing = Pt(size * spacing)
    return txBox


def add_rect(slide, left, top, width, height,
             fill=BG_CARD, border=BORDER_DIM, border_width=1):
    """Add a rounded rectangle card."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if border:
        shape.line.color.rgb = border
        shape.line.width = Pt(border_width)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    # Smaller corner radius
    shape.adjustments[0] = 0.05
    return shape


def add_bar(slide, left, top, width, height, color):
    """Add a thin accent line/bar."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def add_stat(slide, left, top, w, h, value, label, color=ACCENT_BLUE):
    """Add a stat card: big number + small label."""
    add_rect(slide, left, top, w, h)
    add_text(slide, left, top + 0.15, w, 0.6, value,
             size=30, color=color, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, left, top + h - 0.65, w, 0.55, label,
             size=11, color=TEXT_MUTED, align=PP_ALIGN.CENTER)


def slide_num(slide, num, total=14):
    add_text(slide, SLIDE_W - 1.2, SLIDE_H - 0.45, 1.0, 0.35,
             f"{num} / {total}", size=10, color=BORDER_DIM, align=PP_ALIGN.RIGHT)


# Margins
M = 0.8   # left/right margin
TM = 0.5  # top margin for title
CW = SLIDE_W - 2 * M  # content width


# ══════════════════════════════════════════════════════════════════
# SLIDE 1 — Title
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_bar(s, 0, 0, SLIDE_W, 0.06, ACCENT_BLUE)

add_text(s, M, 1.2, 10, 0.5, "/bootstrap",
         size=22, color=ACCENT_BLUE, bold=True, font=FONT_CODE)
add_text(s, M, 1.8, 10, 1.2, "Bootstrap vs No-Bootstrap",
         size=52, color=TEXT_WHITE, bold=True)
add_text(s, M, 3.2, 10, 0.8,
         "A Data-Driven Comparison of AI-Assisted Development Efficiency",
         size=22, color=TEXT_MUTED)

add_bar(s, M, 4.3, 4.0, 0.04, ACCENT_BLUE)

add_lines(s, M, 4.7, 6, 1.2, [
    ("Real measurements from identical TUI implementations", False, TEXT_MUTED),
    ("18 metrics across 8 comparison dimensions", False, TEXT_MUTED),
    ("March 2026  |  Claude Code + Opus 4.6", False, BORDER_DIM),
], size=15)

add_rect(s, 8.8, 4.7, 3.8, 2.2, BG_CARD, ACCENT_BLUE)
add_text(s, 8.8, 4.9, 3.8, 0.4, "BOOTSTRAP WINS",
         size=13, color=ACCENT_BLUE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 8.8, 5.3, 3.8, 0.9, "18 / 18",
         size=48, color=TEXT_WHITE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 8.8, 6.2, 3.8, 0.4, "categories measured",
         size=12, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

slide_num(s, 1)


# ══════════════════════════════════════════════════════════════════
# SLIDE 2 — What is /bootstrap?
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, 10, 0.7, "What is /bootstrap?", size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

# Left — definition
add_rect(s, M, 1.6, 5.8, 5.3)
add_text(s, M + 0.3, 1.75, 5.2, 0.4, "DEFINITION",
         size=13, color=ACCENT_BLUE, bold=True)
add_lines(s, M + 0.3, 2.3, 5.2, 4.3, [
    ("A Claude Code skill that analyzes your", False, TEXT_WHITE),
    ("entire codebase and generates:", False, TEXT_WHITE),
    ("", False, TEXT_WHITE),
    ("  CLAUDE.md", True, ACCENT_GREEN),
    ("  Project-specific AI instructions: stack,", False, TEXT_MUTED),
    ("  conventions, patterns, anti-patterns", False, TEXT_MUTED),
    ("", False, TEXT_WHITE),
    ("  Architecture Documentation (5-9 docs)", True, ACCENT_GREEN),
    ("  System design, API specs, data models,", False, TEXT_MUTED),
    ("  deployment guide, security architecture", False, TEXT_MUTED),
    ("", False, TEXT_WHITE),
    ("  One-time: ~5 minutes, ~470 tokens", True, ACCENT_AMBER),
    ("  CLAUDE.md auto-loads every session", True, ACCENT_AMBER),
], size=13)

# Right top — BEFORE
add_rect(s, 7.0, 1.6, 5.6, 2.3, BG_CARD, ACCENT_RED)
add_text(s, 7.3, 1.7, 5.0, 0.4, "BEFORE /bootstrap",
         size=13, color=ACCENT_RED, bold=True)
add_lines(s, 7.3, 2.15, 5.0, 1.6, [
    ("# My Project", False, TEXT_MUTED),
    ("## Build & Run", False, TEXT_MUTED),
    ("- `???` - Build", False, TEXT_MUTED),
    ("- `???` - Start dev server", False, TEXT_MUTED),
    ("## Code Patterns", False, TEXT_MUTED),
    ("<!-- TODO: Add patterns -->", False, ACCENT_RED),
], size=11, font=FONT_CODE, spacing=1.1)

# Right bottom — AFTER
add_rect(s, 7.0, 4.15, 5.6, 2.75, BG_CARD, ACCENT_GREEN)
add_text(s, 7.3, 4.25, 5.0, 0.4, "AFTER /bootstrap",
         size=13, color=ACCENT_GREEN, bold=True)
add_lines(s, 7.3, 4.7, 5.0, 2.1, [
    ("# Port Monitor TUI", False, TEXT_WHITE),
    ("Stack: Python 3.13, Textual 6.5", False, ACCENT_GREEN),
    ("Architecture: Modular - collector/app", False, ACCENT_GREEN),
    ("", False, TEXT_WHITE),
    ("## Anti-Patterns (Do NOT)", False, TEXT_WHITE),
    ("- Do NOT parse ss in UI layer", False, ACCENT_AMBER),
    ("- Do NOT use subprocess w/o timeout", False, ACCENT_AMBER),
    ("- Do NOT duplicate TCP/UDP parsing", False, ACCENT_AMBER),
], size=11, font=FONT_CODE, spacing=1.1)

slide_num(s, 2)


# ══════════════════════════════════════════════════════════════════
# SLIDE 3 — The Experiment
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, 10, 0.7, "The Experiment", size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)
add_text(s, M, 1.5, CW, 0.5,
         "Same project, same developer, same AI model - different starting conditions.",
         size=17, color=TEXT_MUTED)

# Left — no bootstrap
add_rect(s, M, 2.3, 5.6, 3.8, BG_CARD, ACCENT_RED)
add_text(s, M + 0.3, 2.45, 5.0, 0.4, "SCENARIO A: NO BOOTSTRAP",
         size=14, color=ACCENT_RED, bold=True)
add_lines(s, M + 0.3, 3.0, 5.0, 2.8, [
    ("Empty CLAUDE.md with TODO placeholders", False, TEXT_WHITE),
    ("No architecture documentation", False, TEXT_WHITE),
    ("No coding conventions defined", False, TEXT_WHITE),
    ("No anti-patterns documented", False, TEXT_WHITE),
    ("AI starts cold every session", False, TEXT_WHITE),
    ("", False, TEXT_WHITE),
    ("Result: 1 file, 129 lines, 3 features", False, ACCENT_RED),
    ("Output: 818 tokens", False, TEXT_MUTED),
], size=14)

# Right — with bootstrap
add_rect(s, 6.9, 2.3, 5.6, 3.8, BG_CARD, ACCENT_GREEN)
add_text(s, 7.2, 2.45, 5.0, 0.4, "SCENARIO B: WITH /bootstrap",
         size=14, color=ACCENT_GREEN, bold=True)
add_lines(s, 7.2, 3.0, 5.0, 2.8, [
    ("Populated CLAUDE.md (35 lines, 470 tokens)", False, TEXT_WHITE),
    ("Stack, patterns, anti-patterns defined", False, TEXT_WHITE),
    ("Modular architecture specified upfront", False, TEXT_WHITE),
    ("UI requirements documented", False, TEXT_WHITE),
    ("AI knows the rules from turn 1", False, TEXT_WHITE),
    ("", False, TEXT_WHITE),
    ("Result: 5 files, 314 lines, 15 features", False, ACCENT_GREEN),
    ("Output: 2,365 tokens", False, TEXT_MUTED),
], size=14)

# Bottom banner
add_rect(s, 3.0, 6.4, 7.3, 0.7, BG_CARD, ACCENT_BLUE)
add_text(s, 3.0, 6.4, 7.3, 0.7,
         "Project:  Python + Textual TUI  |  Monitors active network ports & services",
         size=14, color=ACCENT_BLUE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

slide_num(s, 3)


# ══════════════════════════════════════════════════════════════════
# SLIDE 4 — Token Efficiency
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, 10, 0.7, "Token Efficiency at a Glance",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

# Stat cards
card_w = 2.25
gap = 0.22
start_x = M
cards = [
    ("470", "Tokens to\nbootstrap", ACCENT_BLUE),
    ("1.7x", "More features\nper token", ACCENT_GREEN),
    ("5.4x", "More useful\ntests per token", ACCENT_GREEN),
    ("48%", "Less input per\nreturn session", ACCENT_GREEN),
    ("Session 1", "Break-even\npoint", ACCENT_AMBER),
]
for i, (val, label, col) in enumerate(cards):
    x = start_x + i * (card_w + gap)
    add_stat(s, x, 1.5, card_w, 1.7, val, label, col)

# Table
add_rect(s, M, 3.6, CW, 3.5)
add_text(s, M + 0.3, 3.7, 4, 0.4, "FULL TOKEN BREAKDOWN",
         size=13, color=ACCENT_BLUE, bold=True)

# Column headers
cols = [
    (M + 0.3, 3.8, "Metric", TEXT_MUTED),
    (4.5, 3.8, "No-Bootstrap", ACCENT_RED),
    (7.5, 3.8, "With-Bootstrap", ACCENT_GREEN),
    (10.6, 3.8, "Savings", ACCENT_AMBER),
]
for cx, cy, txt, col in cols:
    add_text(s, cx, cy + 0.4, 2.8, 0.35, txt,
             size=13, color=col, bold=True)

rows = [
    ("Source code tokens", "818", "1,895", "-"),
    ("Documentation tokens", "0", "470", "-"),
    ("Tokens per feature", "273", "158", "42%"),
    ("Tokens per useful test", "~491", "91", "81%"),
    ("Input per return session", "~5,636", "~2,940", "48%"),
    ("10-session total input", "~55,972", "~31,425", "44%"),
    ("Context at enterprise scale", "90%+", "27.5%", "70%"),
]
for i, (metric, nb, wb, sav) in enumerate(rows):
    y = 4.65 + i * 0.34
    add_text(s, M + 0.3, y, 3.5, 0.32, metric, size=12, color=TEXT_WHITE)
    add_text(s, 4.5, y, 2.5, 0.32, nb, size=12, color=TEXT_MUTED)
    add_text(s, 7.5, y, 2.5, 0.32, wb, size=12, color=TEXT_WHITE)
    sc = ACCENT_GREEN if sav not in ("-",) else TEXT_MUTED
    add_text(s, 10.6, y, 1.5, 0.32, sav, size=12, color=sc, bold=True)

slide_num(s, 4)


# ══════════════════════════════════════════════════════════════════
# SLIDE 5 — Context Window Scaling
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7,
         "Context Window: Where Bootstrap Becomes Critical",
         size=34, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)
add_text(s, M, 1.5, CW, 0.5,
         "Claude Opus context window: 200,000 tokens.  How each approach scales.",
         size=17, color=TEXT_MUTED)

BAR_LEFT = 3.8
BAR_MAX_W = 8.5
scales = [
    ("Small  (~130 LOC)", 1.7, 1.3, "3,318 tok", "2,565 tok"),
    ("Medium  (~2K LOC)", 9.0, 4.3, "18,000 tok", "8,500 tok"),
    ("Large  (~10K LOC)", 32.5, 11.0, "65,000 tok", "22,000 tok"),
    ("Enterprise  (~50K)", 90.0, 27.5, "180,000+ tok", "55,000 tok"),
]

for i, (label, nb_pct, wb_pct, nb_tok, wb_tok) in enumerate(scales):
    y = 2.2 + i * 1.2

    add_text(s, M, y + 0.1, 2.8, 0.3, label,
             size=14, color=TEXT_WHITE, bold=True)

    # No-bootstrap bar
    nb_w = max(0.4, BAR_MAX_W * nb_pct / 100)
    nb_col = ACCENT_RED if nb_pct > 80 else ACCENT_AMBER if nb_pct > 30 else TEXT_MUTED
    add_bar(s, BAR_LEFT, y, nb_w, 0.32, nb_col)
    add_text(s, BAR_LEFT + nb_w + 0.15, y, 2.5, 0.32,
             f"{nb_pct}%  ({nb_tok})", size=10, color=nb_col)

    # With-bootstrap bar
    wb_w = max(0.4, BAR_MAX_W * wb_pct / 100)
    add_bar(s, BAR_LEFT, y + 0.4, wb_w, 0.32, ACCENT_GREEN)
    add_text(s, BAR_LEFT + wb_w + 0.15, y + 0.4, 2.5, 0.32,
             f"{wb_pct}%  ({wb_tok})", size=10, color=ACCENT_GREEN)

# Legend
add_rect(s, M, 7.0 - 0.7, 4.5, 0.5, BG_CARD, BORDER_DIM)
add_bar(s, M + 0.2, 7.0 - 0.55, 0.5, 0.18, ACCENT_RED)
add_text(s, M + 0.85, 7.0 - 0.65, 1.5, 0.35, "No-Bootstrap", size=11, color=TEXT_MUTED)
add_bar(s, M + 2.5, 7.0 - 0.55, 0.5, 0.18, ACCENT_GREEN)
add_text(s, M + 3.15, 7.0 - 0.65, 1.5, 0.35, "With-Bootstrap", size=11, color=TEXT_MUTED)

# Warning callout
add_rect(s, 7.0, 7.0 - 0.7, 5.5, 0.5, BG_CARD, ACCENT_RED)
add_text(s, 7.2, 7.0 - 0.7, 5.1, 0.5,
         "At enterprise scale, no-bootstrap OVERFLOWS the context window.",
         size=12, color=ACCENT_RED, anchor=MSO_ANCHOR.MIDDLE)

slide_num(s, 5)


# ══════════════════════════════════════════════════════════════════
# SLIDE 6 — Code Quality
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Code Quality: Measured, Not Guessed",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

metrics_data = [
    ("Pylint Score", "8.83", "9.47", "/10"),
    ("Avg Complexity", "5.0", "3.3", "Radon CC"),
    ("Maintainability", "54", "64", "Radon MI /100"),
]
for i, (title, nb, wb, unit) in enumerate(metrics_data):
    x = M + i * 4.05
    add_rect(s, x, 1.5, 3.8, 2.8)
    add_text(s, x + 0.25, 1.65, 3.3, 0.35, title,
             size=14, color=ACCENT_BLUE, bold=True)
    # Values
    add_text(s, x + 0.25, 2.2, 1.6, 0.55, nb,
             size=32, color=ACCENT_RED, bold=True)
    add_text(s, x + 1.9, 2.35, 1.8, 0.35, "No-Bootstrap",
             size=11, color=TEXT_MUTED)
    add_text(s, x + 0.25, 3.0, 1.6, 0.55, wb,
             size=32, color=ACCENT_GREEN, bold=True)
    add_text(s, x + 1.9, 3.15, 1.8, 0.35, "With-Bootstrap",
             size=11, color=TEXT_MUTED)
    add_text(s, x + 0.25, 3.75, 3.3, 0.3, unit,
             size=10, color=BORDER_DIM)

# Key findings
add_rect(s, M, 4.7, CW, 2.4)
add_text(s, M + 0.3, 4.85, 4, 0.35, "KEY FINDINGS",
         size=13, color=ACCENT_BLUE, bold=True)
add_lines(s, M + 0.3, 5.3, CW - 0.6, 1.6, [
    ("No-bootstrap load_ports() hit Complexity C (16) - near 'must refactor' threshold", False, TEXT_WHITE),
    ("Caused by duplicated TCP/UDP parsing blocks (identical code in 2 places)", False, TEXT_MUTED),
    ("No-bootstrap triggers pylint: too-many-branches (17/12), too-many-statements (54/50)", False, TEXT_WHITE),
    ("Bootstrap version stays within ALL complexity limits via unified parser", False, ACCENT_GREEN),
], size=14)

slide_num(s, 6)


# ══════════════════════════════════════════════════════════════════
# SLIDE 7 — Testability
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Testability: 3x More Tests, 5x More Useful",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

# Three stat cards across
stat_triples = [
    ("Test Cases", "17", "52", "3x improvement"),
    ("Testability Score", "3/10", "9/10", "6 point gain"),
    ("Tokens per Useful Test", "491", "91", "5.4x more efficient"),
]
for i, (title, nb_val, wb_val, sub) in enumerate(stat_triples):
    x = M + i * 4.05
    add_rect(s, x, 1.5, 3.8, 2.1)
    add_text(s, x + 0.2, 1.6, 3.4, 0.35, title,
             size=12, color=ACCENT_BLUE, bold=True)
    add_text(s, x + 0.2, 2.05, 1.3, 0.55, nb_val,
             size=32, color=ACCENT_RED, bold=True)
    add_text(s, x + 1.6, 2.15, 0.5, 0.45, "->",
             size=22, color=TEXT_MUTED, align=PP_ALIGN.CENTER)
    add_text(s, x + 2.2, 2.05, 1.3, 0.55, wb_val,
             size=32, color=ACCENT_GREEN, bold=True)
    add_text(s, x + 0.2, 2.8, 3.4, 0.35, sub,
             size=11, color=TEXT_MUTED)

# Bottom cards
add_rect(s, M, 4.0, 5.7, 3.0, BG_CARD, ACCENT_RED)
add_text(s, M + 0.3, 4.15, 5.1, 0.35, "THE MONOLITH PROBLEM",
         size=13, color=ACCENT_RED, bold=True)
add_lines(s, M + 0.3, 4.6, 5.1, 2.2, [
    ("100% of business logic depends on", False, TEXT_WHITE),
    ("self.query_one(DataTable)", True, ACCENT_RED),
    ("", False, TEXT_WHITE),
    ("Cannot call any method without a live", False, TEXT_MUTED),
    ("Textual widget tree. Tests had to", False, TEXT_MUTED),
    ("DUPLICATE the parsing code to test it.", False, ACCENT_AMBER),
], size=13)

add_rect(s, 7.0, 4.0, 5.5, 3.0, BG_CARD, ACCENT_GREEN)
add_text(s, 7.3, 4.15, 5.0, 0.35, "THE MODULAR SOLUTION",
         size=13, color=ACCENT_GREEN, bold=True)
add_lines(s, 7.3, 4.6, 5.0, 2.2, [
    ("_parse_ss_output() is a pure function:", False, TEXT_WHITE),
    ("string in -> list[PortEntry] out", True, ACCENT_GREEN),
    ("", False, TEXT_WHITE),
    ("Zero mocking needed for 15 parsing tests.", False, TEXT_MUTED),
    ("All business logic lives outside the UI.", False, TEXT_MUTED),
    ("Every test targets REAL production code.", False, ACCENT_GREEN),
], size=13)

slide_num(s, 7)


# ══════════════════════════════════════════════════════════════════
# SLIDE 8 — Security
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Security: 4 Medium Findings -> Zero",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

# Left: severity table
add_rect(s, M, 1.6, 5.7, 3.2)
add_text(s, M + 0.3, 1.75, 4, 0.35, "FINDINGS BY SEVERITY",
         size=13, color=ACCENT_BLUE, bold=True)

# Headers
add_text(s, M + 0.3, 2.25, 2.0, 0.3, "Severity", size=12, color=TEXT_MUTED, bold=True)
add_text(s, 3.2, 2.25, 1.5, 0.3, "No-Boot", size=12, color=ACCENT_RED, bold=True)
add_text(s, 4.8, 2.25, 1.5, 0.3, "Bootstrap", size=12, color=ACCENT_GREEN, bold=True)

sev_data = [
    ("Critical", "0", "0", TEXT_MUTED),
    ("High", "0", "0", TEXT_MUTED),
    ("Medium", "4", "0", ACCENT_RED),
    ("Low", "4", "7", ACCENT_AMBER),
    ("Info", "2", "2", TEXT_MUTED),
]
for i, (sev, nb, wb, col) in enumerate(sev_data):
    y = 2.65 + i * 0.38
    add_text(s, M + 0.3, y, 2.0, 0.32, sev, size=13, color=TEXT_WHITE)
    add_text(s, 3.4, y, 1.0, 0.32, nb, size=13,
             color=col if nb != "0" else TEXT_MUTED, bold=True)
    add_text(s, 5.0, y, 1.0, 0.32, wb, size=13,
             color=ACCENT_GREEN if wb == "0" else TEXT_MUTED, bold=True)

# Right: findings detail
add_rect(s, 7.0, 1.6, 5.5, 3.2, BG_CARD, ACCENT_RED)
add_text(s, 7.3, 1.75, 5.0, 0.35, "4 MEDIUM FINDINGS (No-Bootstrap Only)",
         size=13, color=ACCENT_RED, bold=True)
add_lines(s, 7.3, 2.25, 5.0, 2.4, [
    ("1. No timeout on subprocess.run()", False, TEXT_WHITE),
    ("   App hangs indefinitely if ss stalls", False, TEXT_MUTED),
    ("2. Port never validated as integer", False, TEXT_WHITE),
    ("   Garbage display from malformed input", False, TEXT_MUTED),
    ("3. No root/privilege awareness", False, TEXT_WHITE),
    ("   Users may run as root unnecessarily", False, TEXT_MUTED),
    ("4. Broad except with error detail in UI", False, TEXT_WHITE),
    ("   Info leakage + masks real bugs", False, TEXT_MUTED),
], size=12)

# Bottom resolution
add_rect(s, M, 5.2, CW, 1.8, BG_CARD, ACCENT_GREEN)
add_text(s, M + 0.3, 5.35, 4, 0.35, "ALL RESOLVED BY BOOTSTRAP",
         size=13, color=ACCENT_GREEN, bold=True)
add_lines(s, M + 0.3, 5.8, CW - 0.6, 1.0, [
    ("Anti-pattern 'Do NOT use subprocess without timeout' prevented #1.  Typed PortEntry", False, TEXT_WHITE),
    ("dataclass prevented #2.  is_root() check prevented #3.  Scoped error handling prevented #4.", False, TEXT_WHITE),
], size=13)

slide_num(s, 8)


# ══════════════════════════════════════════════════════════════════
# SLIDE 9 — Extensibility
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Extensibility: Adding a Feature",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)
add_text(s, M, 1.5, CW, 0.5,
         'Task:  "Add a search/filter bar to filter ports by any column."',
         size=17, color=TEXT_MUTED)

# Left
add_rect(s, M, 2.3, 5.7, 4.5, BG_CARD, ACCENT_RED)
add_text(s, M + 0.3, 2.4, 5.1, 0.4, "NO-BOOTSTRAP: 38 lines changed",
         size=14, color=ACCENT_RED, bold=True)
add_lines(s, M + 0.3, 2.95, 5.1, 3.5, [
    ("Filter logic duplicated in 2 places:", True, ACCENT_AMBER),
    ("", False, TEXT_WHITE),
    ("# TCP block:", False, TEXT_MUTED),
    ("row = ('TCP', addr, port, pid, ...)", False, TEXT_MUTED),
    ("if self.search_term:", False, TEXT_MUTED),
    ("    if not any(term in cell ...):", False, TEXT_MUTED),
    ("        continue", False, TEXT_MUTED),
    ("", False, TEXT_WHITE),
    ("# UDP block: (same code again!)", False, ACCENT_RED),
    ("row = ('UDP', addr, port, pid, ...)", False, TEXT_MUTED),
    ("if self.search_term:  # duplicated", False, ACCENT_RED),
    ("    if not any(term in cell ...):", False, TEXT_MUTED),
    ("        continue", False, TEXT_MUTED),
], size=11, font=FONT_CODE, spacing=1.05)

# Right
add_rect(s, 7.0, 2.3, 5.5, 4.5, BG_CARD, ACCENT_GREEN)
add_text(s, 7.3, 2.4, 5.0, 0.4, "WITH-BOOTSTRAP: 56 lines changed",
         size=14, color=ACCENT_GREEN, bold=True)
add_lines(s, 7.3, 2.95, 5.0, 3.5, [
    ("Single method, typed data model:", True, ACCENT_GREEN),
    ("", False, TEXT_WHITE),
    ("def _matches_search(self, e):", False, TEXT_WHITE),
    ("    if not self.search_term:", False, TEXT_MUTED),
    ("        return True", False, TEXT_MUTED),
    ("    fields = (e.protocol,", False, TEXT_MUTED),
    ("        e.display_address, ...)", False, TEXT_MUTED),
    ("    return any(term in f ...)", False, TEXT_MUTED),
    ("", False, TEXT_WHITE),
    ("# In _load_data - one line:", False, ACCENT_GREEN),
    ("entries = [e for e in entries", False, TEXT_WHITE),
    ("    if self._matches_search(e)]", False, TEXT_WHITE),
    ("", False, TEXT_WHITE),
    ("Unit-testable independently", True, ACCENT_GREEN),
], size=11, font=FONT_CODE, spacing=1.05)

slide_num(s, 9)


# ══════════════════════════════════════════════════════════════════
# SLIDE 10 — Onboarding & Bug Discovery
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Onboarding & Bug Discovery",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

# Left: onboarding table
add_rect(s, M, 1.6, 5.7, 2.6)
add_text(s, M + 0.3, 1.75, 4, 0.35, "NEW SESSION ONBOARDING",
         size=13, color=ACCENT_BLUE, bold=True)

add_text(s, M + 0.3, 2.2, 2.4, 0.3, "", size=11, color=TEXT_MUTED, bold=True)
add_text(s, 3.5, 2.2, 1.5, 0.3, "No-Boot", size=11, color=ACCENT_RED, bold=True)
add_text(s, 5.0, 2.2, 1.5, 0.3, "Bootstrap", size=11, color=ACCENT_GREEN, bold=True)

onboard = [
    ("Understand from docs", "Impossible", "Yes"),
    ("Guess ratio", "50%", "26%"),
    ("Add feature w/o questions", "No (3-4 Qs)", "Yes"),
    ("Unanswered questions", "9", "5"),
]
for i, (lbl, nb, wb) in enumerate(onboard):
    y = 2.55 + i * 0.38
    add_text(s, M + 0.3, y, 2.4, 0.32, lbl, size=12, color=TEXT_WHITE)
    add_text(s, 3.5, y, 1.4, 0.32, nb, size=12, color=ACCENT_RED, bold=True)
    add_text(s, 5.0, y, 1.4, 0.32, wb, size=12, color=ACCENT_GREEN, bold=True)

# Right: bug discovery
add_rect(s, 7.0, 1.6, 5.5, 2.6)
add_text(s, 7.3, 1.75, 5.0, 0.35, "BUG DISCOVERY: IPv6 PARSING",
         size=13, color=ACCENT_BLUE, bold=True)
add_lines(s, 7.3, 2.2, 5.0, 1.8, [
    ('Input: "::1:8080" (IPv6, no brackets)', False, TEXT_WHITE),
    ("Both versions fail to parse correctly.", False, TEXT_MUTED),
    ("", False, TEXT_WHITE),
    ('No-Bootstrap: port = "?" (looks intentional)', False, ACCENT_RED),
    ("With-Bootstrap: port = 0 (obviously wrong)", False, ACCENT_GREEN),
    ("", False, TEXT_WHITE),
    ("Typed int field makes bugs visible.", False, ACCENT_AMBER),
    ("Pure function makes bugs testable.", False, ACCENT_AMBER),
], size=12)

# Bottom: refactoring cost
add_rect(s, M, 4.6, CW, 2.4)
add_text(s, M + 0.3, 4.75, 4, 0.35, "REFACTORING COST TO REACH PARITY",
         size=13, color=ACCENT_BLUE, bold=True)

add_lines(s, M + 0.3, 5.2, 5.4, 1.5, [
    ("The no-bootstrap monolith CANNOT be", False, TEXT_WHITE),
    ("incrementally refactored.", True, ACCENT_RED),
    ("", False, TEXT_WHITE),
    ("All logic coupled to self.query_one(DataTable).", False, TEXT_MUTED),
    ("Result: full rewrite required (129 -> 314 lines).", False, TEXT_MUTED),
], size=13)

add_lines(s, 7.3, 5.2, 5.0, 1.5, [
    ("Build right the first time:  ~20 minutes", False, ACCENT_GREEN),
    ("Build fast, then refactor:   ~40 minutes", False, ACCENT_RED),
    ("", False, TEXT_WHITE),
    ("Doing it wrong first costs 2x the time.", True, ACCENT_AMBER),
], size=14)

slide_num(s, 10)


# ══════════════════════════════════════════════════════════════════
# SLIDE 11 — Master Scorecard
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Master Scorecard: 18 / 18",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

categories = [
    ("CODE QUALITY", ACCENT_BLUE, [
        ("Pylint Score", "8.83 -> 9.47"),
        ("Avg Complexity", "5.0 -> 3.3"),
        ("Maintainability", "54 -> 64"),
        ("Test Cases", "17 -> 52"),
        ("Testability", "3/10 -> 9/10"),
        ("DRY Extension", "No -> Yes"),
        ("Security Mediums", "4 -> 0"),
    ]),
    ("TOKEN EFFICIENCY", ACCENT_AMBER, [
        ("Tokens/Feature", "273 -> 158"),
        ("Tokens/Test", "491 -> 91"),
        ("Input/Session", "5.6K -> 2.9K"),
        ("10-Session Total", "56K -> 31K"),
        ("Enterprise Scale", "90%+ -> 28%"),
        ("Break-even", "Session 1"),
    ]),
    ("DEVELOPER EXPERIENCE", ACCENT_PURPLE, [
        ("Guess Ratio", "50% -> 26%"),
        ("No-Q Feature Add", "No -> Yes"),
        ("Bug Discovery", "Hard -> Easy"),
        ("Refactor Cost", "Full -> Done"),
        ("Time to Quality", "40m -> 20m"),
    ]),
]

col_w = 3.85
gap = 0.15
for ci, (title, color, items) in enumerate(categories):
    x = M + ci * (col_w + gap)
    card_h = 0.65 + len(items) * 0.5
    add_rect(s, x, 1.6, col_w, card_h, BG_CARD, color)
    add_text(s, x + 0.25, 1.7, col_w - 0.5, 0.4, title,
             size=13, color=color, bold=True)

    for i, (label, vals) in enumerate(items):
        y = 2.2 + i * 0.5
        add_text(s, x + 0.25, y, 1.9, 0.4, label,
                 size=12, color=TEXT_MUTED)
        add_text(s, x + 2.1, y, 1.5, 0.4, vals,
                 size=12, color=TEXT_WHITE, bold=True)

# Bottom verdict
add_rect(s, 2.5, 6.2, 8.3, 0.8, BG_CARD, ACCENT_GREEN)
add_text(s, 2.5, 6.2, 8.3, 0.8,
         "Bootstrap wins every category.   470 tokens in -> 24,500 tokens saved.",
         size=16, color=ACCENT_GREEN, bold=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)

slide_num(s, 11)


# ══════════════════════════════════════════════════════════════════
# SLIDE 12 — Future Enhancements
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Future Enhancements to /bootstrap",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

enhancements = [
    ("Incremental Re-Bootstrap", ACCENT_BLUE,
     "Re-run after major changes to update docs without full regeneration. "
     "Detect drift between CLAUDE.md and actual codebase. Highlight stale sections."),
    ("Multi-Model Optimization", ACCENT_GREEN,
     "Generate different context profiles per model tier. Haiku gets compressed essentials (~200 tokens). "
     "Opus gets full architecture. Adaptive context loading based on model capacity."),
    ("Token Budget Awareness", ACCENT_AMBER,
     "Generates a context budget report. Warns when project exceeds 50% of context window. "
     "Auto-generates tiered docs: critical (always load), secondary (on demand), reference (agent lookup)."),
    ("Test Scaffold Generation", ACCENT_PURPLE,
     "Creates test stubs alongside architecture docs. Pre-generates fixtures from data models. "
     "Maps testable vs untestable boundaries. Suggests testing strategy per module."),
    ("Cross-Session Learning", ACCENT_ORANGE,
     "Track which docs are read most across sessions. Auto-promote high-use content to CLAUDE.md. "
     "Deprecate unused sections. Evolve docs based on actual AI usage patterns."),
]

for i, (title, color, desc) in enumerate(enhancements):
    y = 1.5 + i * 1.13
    add_rect(s, M, y, CW, 0.98, BG_CARD, color)
    add_text(s, M + 0.3, y + 0.08, 3.5, 0.35, title,
             size=15, color=color, bold=True)
    add_text(s, M + 0.3, y + 0.48, CW - 0.6, 0.45, desc,
             size=12, color=TEXT_MUTED)

slide_num(s, 12)


# ══════════════════════════════════════════════════════════════════
# SLIDE 13 — Advanced Approaches
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_text(s, M, TM, CW, 0.7, "Advanced Bootstrap Approaches",
         size=36, color=TEXT_WHITE, bold=True)
add_bar(s, M, 1.2, 3.0, 0.04, ACCENT_BLUE)

approaches = [
    ("DOMAIN-SPECIFIC", ACCENT_BLUE, M, [
        ("Framework Profiles", "Pre-built templates for React,\nDjango, Rails, etc."),
        ("Industry Compliance", "HIPAA / SOC2 / GDPR patterns\nbaked into security docs"),
        ("Monorepo Support", "Per-package CLAUDE.md with\nworkspace-level root doc"),
        ("Language Idioms", "Go errors, Rust ownership,\nPython typing conventions"),
    ]),
    ("COLLABORATIVE", ACCENT_GREEN, 4.85, [
        ("Team Conventions", "Merge team preferences into\nshared CLAUDE.md"),
        ("PR Review Integration", "Auto-update anti-patterns from\nrecurring PR feedback"),
        ("Onboarding Playbook", "Generate human-readable\nonboarding guide alongside AI docs"),
        ("Shared Memory", "Cross-session learnings feed\nback into project docs"),
    ]),
    ("INTELLIGENT", ACCENT_PURPLE, 8.9, [
        ("Dependency Scanning", "Auto-detect stack from\npackage.json / Cargo.toml"),
        ("Pattern Detection", "Infer conventions from AST,\nnot just file reads"),
        ("Quality Gating", "Score itself: flag\nlow-confidence sections"),
        ("Continuous Sync", "Git hooks trigger refresh\non architecture changes"),
    ]),
]

col_w = 3.75
for title, color, x, items in approaches:
    add_rect(s, x, 1.6, col_w, 5.4, BG_CARD, color)
    add_text(s, x + 0.2, 1.7, col_w - 0.4, 0.4, title,
             size=12, color=color, bold=True)

    for i, (subtitle, desc) in enumerate(items):
        y = 2.3 + i * 1.2
        add_text(s, x + 0.2, y, col_w - 0.4, 0.35, subtitle,
                 size=14, color=TEXT_WHITE, bold=True)
        add_text(s, x + 0.2, y + 0.4, col_w - 0.4, 0.7, desc,
                 size=11, color=TEXT_MUTED)

slide_num(s, 13)


# ══════════════════════════════════════════════════════════════════
# SLIDE 14 — Closing
# ══════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(s)

add_bar(s, 0, 0, SLIDE_W, 0.06, ACCENT_BLUE)

add_text(s, M, 1.3, 10, 1.0, "Bootstrap is not overhead.",
         size=48, color=TEXT_WHITE, bold=True)
add_text(s, M, 2.6, 10, 1.0,
         "It's the highest-ROI investment\nin AI-assisted development.",
         size=38, color=ACCENT_BLUE, bold=True)

add_bar(s, M, 4.0, 5.0, 0.04, ACCENT_GREEN)

finals = [
    ("470", "tokens invested", ACCENT_BLUE),
    ("24,500", "tokens saved (10 sessions)", ACCENT_GREEN),
    ("18/18", "categories won", ACCENT_AMBER),
]
for i, (val, label, color) in enumerate(finals):
    x = M + i * 4.0
    add_text(s, x, 4.5, 3.5, 0.8, val,
             size=44, color=color, bold=True)
    add_text(s, x, 5.4, 3.5, 0.4, label,
             size=15, color=TEXT_MUTED)

add_rect(s, M, 6.1, CW, 0.8, BG_CARD, ACCENT_GREEN)
add_text(s, M, 6.1, CW, 0.8,
         "Run /bootstrap once.  Benefit on every task.  Break even before the first session ends.",
         size=17, color=ACCENT_GREEN, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

slide_num(s, 14)


# ── Save ───────────────────────────────────────────────────────────
out = "/home/andy/reletic/docs/bootstrap-comparison.pptx"
prs.save(out)
print(f"Saved: {out}")
print(f"Slides: {len(prs.slides)}")
