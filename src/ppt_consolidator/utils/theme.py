"""
Styling constants and helpers for python-pptx rendering.
Uses the Midnight Executive palette for a professional, neutral output.
"""

from pptx.util import Pt, Inches, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN


# ── Palette ──────────────────────────────────────────────────────────────────

class Colors:
    PRIMARY = RGBColor(0x1E, 0x27, 0x61)        # navy
    SECONDARY = RGBColor(0xCA, 0xDC, 0xFC)       # ice blue
    ACCENT = RGBColor(0xFF, 0xFF, 0xFF)           # white
    DARK_BG = RGBColor(0x12, 0x18, 0x3D)         # deep navy (title/divider slides)
    LIGHT_BG = RGBColor(0xF8, 0xF9, 0xFF)        # near-white (content slides)
    TEXT_DARK = RGBColor(0x1A, 0x1A, 0x2E)       # near-black body text
    TEXT_LIGHT = RGBColor(0xFF, 0xFF, 0xFF)       # white text (dark backgrounds)
    TEXT_MUTED = RGBColor(0x7A, 0x8A, 0xB0)      # muted for captions/sources
    DIVIDER_BG = RGBColor(0x02, 0x3E, 0x8A)      # section divider blue
    TOC_BG = RGBColor(0x1E, 0x27, 0x61)          # TOC same as primary


# ── Fonts ─────────────────────────────────────────────────────────────────────

class Fonts:
    HEADER = "Calibri"
    BODY = "Calibri Light"


# ── Font sizes ────────────────────────────────────────────────────────────────

class FontSizes:
    COVER_TITLE = Pt(40)
    COVER_SUBTITLE = Pt(18)
    SLIDE_TITLE = Pt(28)
    SECTION_HEADER = Pt(22)
    BODY = Pt(14)
    BULLET = Pt(13)
    CAPTION = Pt(10)
    TOC_ITEM = Pt(16)
    DIVIDER_TITLE = Pt(36)


# ── Slide dimensions (widescreen 16:9) ────────────────────────────────────────

SLIDE_WIDTH = Inches(13.33)
SLIDE_HEIGHT = Inches(7.5)


# ── Layout margins ────────────────────────────────────────────────────────────

class Margins:
    LEFT = Inches(0.6)
    RIGHT = Inches(0.6)
    TOP = Inches(0.5)
    BOTTOM = Inches(0.4)
    CONTENT_TOP = Inches(1.4)       # below title
    CONTENT_WIDTH = Inches(12.13)   # SLIDE_WIDTH - LEFT - RIGHT
    CONTENT_HEIGHT = Inches(5.3)    # below title to near bottom


# ── Helper functions ──────────────────────────────────────────────────────────

def set_font(run, font_name: str, size: Emu, bold: bool = False, color: RGBColor = None):
    run.font.name = font_name
    run.font.size = size
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


def fill_solid(shape, color: RGBColor):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color


def add_background(slide, color: RGBColor):
    """Fill slide background with a solid color."""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color