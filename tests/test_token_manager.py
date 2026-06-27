"""
Tests for token_manager utilities.
Pure logic tests — no API calls, no file I/O.
"""

import pytest
from ppt_consolidator.utils.token_manager import (
    estimate_tokens,
    deck_to_text,
)
from ppt_consolidator.models.schemas import ParsedDeck, ParsedSlide


# ── Fixtures ──────────────────────────────────────────────────────────────────

def make_deck(name: str, n_slides: int, chars_per_slide: int = 200) -> ParsedDeck:
    slides = [
        ParsedSlide(
            index=i,
            title=f"Slide {i}",
            content=[f"Content for slide {i} " * (chars_per_slide // 20)],
            raw_text=f"Title: Slide {i}\n" + ("x " * (chars_per_slide // 2)),
        )
        for i in range(1, n_slides + 1)
    ]
    return ParsedDeck(
        deck_name=name,
        file_path=f"/tmp/{name}.pptx",
        total_slides=n_slides,
        slides=slides,
    )


# ── estimate_tokens ───────────────────────────────────────────────────────────

class TestEstimateTokens:
    def test_empty_string(self):
        assert estimate_tokens("") == 1   # min 1

    def test_approximate_ratio(self):
        text = "a" * 400
        assert estimate_tokens(text) == 100

    def test_longer_text_more_tokens(self):
        short = estimate_tokens("hello world")
        long = estimate_tokens("hello world " * 100)
        assert long > short


# ── deck_to_text ──────────────────────────────────────────────────────────────

class TestDeckToText:
    def test_contains_deck_name(self, sales_deck):
        text = deck_to_text(sales_deck)
        assert sales_deck.deck_name in text

    def test_contains_slide_titles(self, sales_deck):
        text = deck_to_text(sales_deck)
        for slide in sales_deck.slides:
            if slide.title:
                assert slide.title in text

    def test_contains_content(self, sales_deck):
        text = deck_to_text(sales_deck)
        for slide in sales_deck.slides:
            for bullet in slide.content:
                assert bullet in text

    def test_visual_flags_shown(self):
        deck = ParsedDeck(
            deck_name="visual_deck",
            file_path="/tmp/vis.pptx",
            total_slides=1,
            slides=[ParsedSlide(index=1, title="Charts", has_images=True, has_charts=True,
                                raw_text="Title: Charts")],
        )
        text = deck_to_text(deck)
        assert "has_images" in text
        assert "has_charts" in text