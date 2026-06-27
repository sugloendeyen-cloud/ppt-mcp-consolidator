"""
Shared pytest fixtures — available to all test modules automatically.
"""

import os
import tempfile
import pytest
from pptx import Presentation
from pptx.util import Inches

from ppt_consolidator.models.schemas import (
    ParsedDeck, ParsedSlide, SlideType, FinalSlide,
)


# ── PPTX fixture factory ──────────────────────────────────────────────────────

def make_pptx(slides_data: list[dict]) -> str:
    """Create a temp .pptx and return its absolute path."""
    prs = Presentation()
    blank = prs.slide_layouts[6]
    for sd in slides_data:
        slide = prs.slides.add_slide(blank)
        tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(1))
        tb.text_frame.text = sd.get("title", "")
        if sd.get("content"):
            cb = slide.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(9), Inches(4))
            cb.text_frame.text = sd["content"]
    tmp = tempfile.NamedTemporaryFile(suffix=".pptx", delete=False)
    prs.save(tmp.name)
    tmp.close()
    return tmp.name


@pytest.fixture
def tmp_pptx_factory():
    """Yields a factory; cleans up all created files after the test."""
    paths = []

    def factory(slides_data: list[dict]) -> str:
        p = make_pptx(slides_data)
        paths.append(p)
        return p

    yield factory

    for p in paths:
        try:
            os.unlink(p)
        except OSError:
            pass


# ── Parsed model fixtures ─────────────────────────────────────────────────────

@pytest.fixture
def sales_deck() -> ParsedDeck:
    return ParsedDeck(
        deck_name="Q3 Sales Report",
        file_path="/tmp/q3.pptx",
        total_slides=3,
        slides=[
            ParsedSlide(index=1, title="Overview",
                        content=["Revenue up 15%", "Beat forecast by 8%"],
                        raw_text="Title: Overview\nRevenue up 15%\nBeat forecast by 8%"),
            ParsedSlide(index=2, title="Regional Breakdown",
                        content=["APAC leads at 42%", "EMEA grew 18% YoY"],
                        raw_text="Title: Regional Breakdown\nAPAC leads at 42%\nEMEA grew 18% YoY"),
            ParsedSlide(index=3, title="Thank You",
                        content=[],
                        raw_text="Title: Thank You"),
        ],
    )


@pytest.fixture
def roadmap_deck() -> ParsedDeck:
    return ParsedDeck(
        deck_name="Product Roadmap",
        file_path="/tmp/roadmap.pptx",
        total_slides=3,
        slides=[
            ParsedSlide(index=1, title="2025 Priorities",
                        content=["Launch v2.0", "Expand API surface", "Mobile parity"],
                        raw_text="Title: 2025 Priorities\nLaunch v2.0\nExpand API surface\nMobile parity"),
            ParsedSlide(index=2, title="Timeline",
                        content=["Q1: Beta", "Q2: GA", "Q3: Mobile"],
                        raw_text="Title: Timeline\nQ1: Beta\nQ2: GA\nQ3: Mobile"),
            ParsedSlide(index=3, title="Risks",
                        content=["Staffing dependency on infra team"],
                        raw_text="Title: Risks\nStaffing dependency on infra team"),
        ],
    )


@pytest.fixture
def sample_decks(sales_deck, roadmap_deck) -> list[ParsedDeck]:
    return [sales_deck, roadmap_deck]


@pytest.fixture
def sample_synthesized():
    """Simple presentation object for testing renderer."""
    from ppt_consolidator.models.schemas import FinalSlide
    
    class SimplePresentation:
        def __init__(self):
            self.title = "Test Presentation"
            self.goal = "Test goal"
            self.source_decks = ["Deck1", "Deck2"]
            self.slides = [
                FinalSlide(
                    slide_type=SlideType.TITLE,
                    title="Test Presentation",
                    content=["Test goal"],
                    source_references=["Deck1", "Deck2"],
                ),
                FinalSlide(
                    slide_type=SlideType.CONTENT,
                    title="Overview",
                    content=["Point 1", "Point 2"],
                    speaker_notes="Speaker notes here",
                    source_references=["Deck1 - Slide 1"],
                ),
                FinalSlide(
                    slide_type=SlideType.CONCLUSION,
                    title="Thank You",
                    content=["End of presentation"],
                    source_references=["Deck2"],
                ),
            ]
    
    return SimplePresentation()
