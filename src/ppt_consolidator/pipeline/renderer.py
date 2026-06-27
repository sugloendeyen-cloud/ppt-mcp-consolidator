"""
Renderer: builds the output .pptx from SynthesizedPresentation.
Uses python-pptx with the Midnight Executive theme.
No AI involved — pure layout and rendering.
"""

import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

from ppt_consolidator.models.schemas import (
    SynthesizedPresentation, FinalSlide, SlideType
)
from ppt_consolidator.utils.theme import (
    Colors, Fonts, FontSizes, Margins,
    SLIDE_WIDTH, SLIDE_HEIGHT,
    set_font, fill_solid, add_background
)


def render_presentation(
    synth: SynthesizedPresentation,
    output_dir: str = "output",
    filename: str | None = None,
) -> str:
    """Renders the synthesized presentation and returns the output file path."""
    os.makedirs(output_dir, exist_ok=True)

    safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in synth.title)
    out_filename = filename or f"{safe_title[:60]}_consolidated.pptx"
    out_path = os.path.join(output_dir, out_filename)

    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT

    # Use blank layout for full control
    blank_layout = prs.slide_layouts[6]

    for slide_data in synth.slides:
        slide = prs.slides.add_slide(blank_layout)
        _render_slide(slide, slide_data, synth)

    prs.save(out_path)
    return out_path


# ── Slide dispatch ────────────────────────────────────────────────────────────

def _render_slide(slide, data: FinalSlide, synth: SynthesizedPresentation):
    dispatch = {
        SlideType.TITLE: _render_cover,
        SlideType.TABLE_OF_CONTENTS: _render_toc,
        SlideType.SECTION_HEADER: _render_section_divider,
        SlideType.DIVIDER: _render_section_divider,
        SlideType.CONTENT: _render_content,
        SlideType.CONCLUSION: _render_conclusion,
    }
    renderer = dispatch.get(data.slide_type, _render_content)
    renderer(slide, data, synth)


# ── Cover slide ───────────────────────────────────────────────────────────────

def _render_cover(slide, data: FinalSlide, synth: SynthesizedPresentation):
    add_background(slide, Colors.DARK_BG)

    # Title
    title_box = slide.shapes.add_textbox(
        Margins.LEFT, Inches(2.2), Inches(11.0), Inches(1.8)
    )
    tf = title_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run = p.add_run()
    run.text = data.title
    set_font(run, Fonts.HEADER, FontSizes.COVER_TITLE, bold=True, color=Colors.ACCENT)

    # Subtitle / summary
    if data.content:
        sub_box = slide.shapes.add_textbox(
            Margins.LEFT, Inches(4.2), Inches(9.0), Inches(1.2)
        )
        tf2 = sub_box.text_frame
        tf2.word_wrap = True
        p2 = tf2.paragraphs[0]
        p2.alignment = PP_ALIGN.LEFT
        run2 = p2.add_run()
        run2.text = data.content[0]
        set_font(run2, Fonts.BODY, FontSizes.COVER_SUBTITLE, color=Colors.SECONDARY)

    # Source deck list
    if synth.source_decks:
        src_box = slide.shapes.add_textbox(
            Margins.LEFT, Inches(5.8), Inches(9.0), Inches(0.6)
        )
        tf3 = src_box.text_frame
        p3 = tf3.paragraphs[0]
        run3 = p3.add_run()
        run3.text = f"Sources: {' · '.join(synth.source_decks)}"
        set_font(run3, Fonts.BODY, FontSizes.CAPTION, color=Colors.TEXT_MUTED)

    # Decorative left accent bar
    bar = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(0), Inches(1.8), Inches(0.12), Inches(4.2)
    )
    fill_solid(bar, Colors.SECONDARY)
    bar.line.fill.background()


# ── Table of Contents ─────────────────────────────────────────────────────────

def _render_toc(slide, data: FinalSlide, synth: SynthesizedPresentation):
    add_background(slide, Colors.LIGHT_BG)
    _add_slide_title(slide, data.title, Colors.PRIMARY)

    # Collect unique sections from the presentation
    sections = []
    seen = set()
    for sl in synth.slides:
        if sl.section and sl.section not in seen and sl.slide_type not in (
            SlideType.TITLE, SlideType.TABLE_OF_CONTENTS
        ):
            sections.append(sl.section)
            seen.add(sl.section)

    items = data.content if data.content else sections
    col_break = max(1, len(items) // 2 + len(items) % 2)
    left_items = items[:col_break]
    right_items = items[col_break:]

    _add_toc_column(slide, left_items, Margins.LEFT, start_num=1)
    if right_items:
        _add_toc_column(slide, right_items, Inches(6.9), start_num=col_break + 1)


def _add_toc_column(slide, items: list[str], left: Emu, start_num: int):
    box = slide.shapes.add_textbox(left, Margins.CONTENT_TOP, Inches(5.8), Inches(5.0))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
        p.space_before = Pt(8)
        run = p.add_run()
        run.text = f"{start_num + i:02d}.  {item}"
        set_font(run, Fonts.BODY, FontSizes.TOC_ITEM, color=Colors.TEXT_DARK)


# ── Section divider ───────────────────────────────────────────────────────────

def _render_section_divider(slide, data: FinalSlide, synth: SynthesizedPresentation):
    add_background(slide, Colors.DIVIDER_BG)

    # Large section title
    box = slide.shapes.add_textbox(
        Margins.LEFT, Inches(2.6), Inches(11.0), Inches(1.8)
    )
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run = p.add_run()
    run.text = data.title
    set_font(run, Fonts.HEADER, FontSizes.DIVIDER_TITLE, bold=True, color=Colors.ACCENT)

    # Sub-themes covered
    if data.content:
        sub_box = slide.shapes.add_textbox(
            Margins.LEFT, Inches(4.6), Inches(9.0), Inches(0.8)
        )
        tf2 = sub_box.text_frame
        tf2.word_wrap = True
        p2 = tf2.paragraphs[0]
        run2 = p2.add_run()
        run2.text = "  ·  ".join(data.content[:3])
        set_font(run2, Fonts.BODY, Pt(14), color=Colors.SECONDARY)

    # Bottom accent line
    bar = slide.shapes.add_shape(
        1, Margins.LEFT, Inches(6.8), Inches(5.0), Pt(3)
    )
    fill_solid(bar, Colors.SECONDARY)
    bar.line.fill.background()


# ── Content slide ─────────────────────────────────────────────────────────────

def _render_content(slide, data: FinalSlide, synth: SynthesizedPresentation):
    add_background(slide, Colors.LIGHT_BG)
    _add_slide_title(slide, data.title, Colors.PRIMARY)

    if data.content:
        body_box = slide.shapes.add_textbox(
            Margins.LEFT, Margins.CONTENT_TOP, Margins.CONTENT_WIDTH, Inches(4.8)
        )
        tf = body_box.text_frame
        tf.word_wrap = True
        for i, bullet in enumerate(data.content):
            p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
            p.space_before = Pt(6)
            p.level = 0
            run = p.add_run()
            run.text = f"▸  {bullet}"
            set_font(run, Fonts.BODY, FontSizes.BULLET, color=Colors.TEXT_DARK)

    # Source reference footer
    if data.source_references:
        _add_footer(slide, "Sources: " + "  ·  ".join(data.source_references[:3]))

    # Speaker notes
    if data.speaker_notes:
        _add_speaker_notes(slide, data.speaker_notes)


# ── Conclusion slide ──────────────────────────────────────────────────────────

def _render_conclusion(slide, data: FinalSlide, synth: SynthesizedPresentation):
    add_background(slide, Colors.DARK_BG)
    _add_slide_title(slide, data.title, Colors.ACCENT)

    if data.content:
        body_box = slide.shapes.add_textbox(
            Margins.LEFT, Margins.CONTENT_TOP, Margins.CONTENT_WIDTH, Inches(4.6)
        )
        tf = body_box.text_frame
        tf.word_wrap = True
        for i, point in enumerate(data.content):
            p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
            p.space_before = Pt(8)
            run = p.add_run()
            run.text = f"✓  {point}"
            set_font(run, Fonts.BODY, FontSizes.BULLET, bold=True, color=Colors.SECONDARY)

    if data.speaker_notes:
        _add_speaker_notes(slide, data.speaker_notes)


# ── Shared helpers ────────────────────────────────────────────────────────────

def _add_slide_title(slide, title: str, color: RGBColor):
    title_box = slide.shapes.add_textbox(
        Margins.LEFT, Margins.TOP, Margins.CONTENT_WIDTH, Inches(0.75)
    )
    tf = title_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    set_font(run, Fonts.HEADER, FontSizes.SLIDE_TITLE, bold=True, color=color)


def _add_footer(slide, text: str):
    footer_box = slide.shapes.add_textbox(
        Margins.LEFT, Inches(6.9), Margins.CONTENT_WIDTH, Inches(0.4)
    )
    tf = footer_box.text_frame
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    set_font(run, Fonts.BODY, FontSizes.CAPTION, color=Colors.TEXT_MUTED)


def _add_speaker_notes(slide, notes: str):
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes