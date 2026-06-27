"""
Tests for the PPT parser module.
Uses python-pptx to create fixture presentations in-memory.
"""

import pytest
import os
import tempfile
from pptx import Presentation
from pptx.util import Inches

from ppt_consolidator.pipeline.parser import parse_presentation, parse_presentations
from ppt_consolidator.models.schemas import ParsedDeck, ParsedSlide


def _make_test_pptx(slides_data: list[dict]) -> str:
    """Helper: create a temp .pptx file and return its path."""
    prs = Presentation()
    blank_layout = prs.slide_layouts[6]

    for slide_data in slides_data:
        slide = prs.slides.add_slide(blank_layout)
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(8), Inches(1))
        title_box.text_frame.text = slide_data.get("title", "")
        if slide_data.get("content"):
            body_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(8), Inches(4))
            body_box.text_frame.text = slide_data["content"]

    tmp = tempfile.NamedTemporaryFile(suffix=".pptx", delete=False)
    prs.save(tmp.name)
    return tmp.name


class TestParsePresentation:
    def test_basic_parse(self):
        path = _make_test_pptx([
            {"title": "Intro", "content": "This is the intro slide."},
            {"title": "Market Analysis", "content": "Market is growing at 12% YoY."},
        ])
        try:
            deck = parse_presentation(path)
            assert isinstance(deck, ParsedDeck)
            assert deck.total_slides == 2
            assert len(deck.slides) == 2
        finally:
            os.unlink(path)

    def test_slide_content_extracted(self):
        path = _make_test_pptx([
            {"title": "Revenue", "content": "Q3 revenue hit $5M."},
        ])
        try:
            deck = parse_presentation(path)
            slide = deck.slides[0]
            assert isinstance(slide, ParsedSlide)
            assert "Q3 revenue hit $5M." in slide.raw_text
        finally:
            os.unlink(path)

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            parse_presentation("/nonexistent/path/file.pptx")

    def test_wrong_extension(self):
        with pytest.raises(ValueError):
            parse_presentation("/tmp/something.pdf")

    def test_parse_multiple(self):
        paths = [
            _make_test_pptx([{"title": f"Deck {i} Slide 1", "content": f"Content {i}"}])
            for i in range(3)
        ]
        try:
            decks = parse_presentations(paths)
            assert len(decks) == 3
            assert all(d.total_slides == 1 for d in decks)
        finally:
            for p in paths:
                os.unlink(p)

    def test_deck_name_from_filename(self):
        path = _make_test_pptx([{"title": "Slide", "content": "Body"}])
        try:
            deck = parse_presentation(path)
            # Deck name should be the stem of the file
            assert deck.deck_name == os.path.splitext(os.path.basename(path))[0]
        finally:
            os.unlink(path)