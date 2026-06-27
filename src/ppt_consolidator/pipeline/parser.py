"""
Parses .pptx files into structured ParsedDeck objects.
No AI involved — pure python-pptx extraction.
"""

import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches
from pptx.enum.shapes import MSO_SHAPE_TYPE

from ppt_consolidator.models.schemas import ParsedDeck, ParsedSlide


def parse_presentation(file_path: str) -> ParsedDeck:
    path = Path(file_path)
    if path.suffix.lower() != ".pptx":
        raise ValueError(f"Expected .pptx file, got: {path.suffix}")
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    prs = Presentation(str(path))
    slides: list[ParsedSlide] = []

    for idx, slide in enumerate(prs.slides, start=1):
        parsed = _parse_slide(idx, slide)
        slides.append(parsed)

    return ParsedDeck(
        deck_name=path.stem,
        file_path=str(path.resolve()),
        total_slides=len(slides),
        slides=slides,
    )


def parse_presentations(file_paths: list[str]) -> list[ParsedDeck]:
    decks = []
    for fp in file_paths:
        deck = parse_presentation(fp)
        decks.append(deck)
    return decks


# ── Internal helpers ──────────────────────────────────────────────────────────

def _parse_slide(index: int, slide) -> ParsedSlide:
    title = _extract_title(slide)
    content_lines, raw_parts = _extract_content(slide)
    notes = _extract_notes(slide)
    has_images, has_charts, has_tables = _detect_visuals(slide)

    raw_text_parts = []
    if title:
        raw_text_parts.append(f"Title: {title}")
    raw_text_parts.extend(raw_parts)
    if notes:
        raw_text_parts.append(f"Notes: {notes}")

    return ParsedSlide(
        index=index,
        title=title,
        content=content_lines,
        notes=notes,
        has_images=has_images,
        has_charts=has_charts,
        has_tables=has_tables,
        raw_text="\n".join(raw_text_parts),
    )


def _extract_title(slide) -> str | None:
    if slide.shapes.title and slide.shapes.title.has_text_frame:
        text = slide.shapes.title.text_frame.text.strip()
        return text if text else None
    # Fallback: look for a large text box in the top portion
    for shape in slide.shapes:
        if shape.has_text_frame:
            top_inches = shape.top / 914400  # EMU → inches
            if top_inches < 1.5:
                text = shape.text_frame.text.strip()
                if text:
                    return text
    return None


def _extract_content(slide) -> tuple[list[str], list[str]]:
    """Returns (bullet list, raw text parts) from non-title shapes."""
    bullets: list[str] = []
    raw_parts: list[str] = []
    title_shape = slide.shapes.title

    for shape in slide.shapes:
        if shape == title_shape:
            continue
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                text = para.text.strip()
                if text:
                    bullets.append(text)
                    raw_parts.append(text)
        elif shape.has_table:
            table_text = _extract_table(shape.table)
            raw_parts.append(table_text)
            bullets.append(f"[Table: {table_text[:100]}...]")

    return bullets, raw_parts


def _extract_table(table) -> str:
    rows = []
    for row in table.rows:
        cells = [cell.text.strip() for cell in row.cells]
        rows.append(" | ".join(cells))
    return "\n".join(rows)


def _extract_notes(slide) -> str | None:
    try:
        notes_slide = slide.notes_slide
        tf = notes_slide.notes_text_frame
        text = tf.text.strip()
        return text if text else None
    except Exception:
        return None


def _detect_visuals(slide) -> tuple[bool, bool, bool]:
    has_images = False
    has_charts = False
    has_tables = False

    for shape in slide.shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            has_images = True
        elif shape.shape_type == MSO_SHAPE_TYPE.CHART:
            has_charts = True
        elif shape.has_table:
            has_tables = True

    return has_images, has_charts, has_tables