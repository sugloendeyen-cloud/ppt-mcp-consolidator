"""
Tests for pipeline stages: parser and merger.
No external dependencies — all tests use in-memory fixtures.
"""

import pytest
from ppt_consolidator.models.schemas import ParsedDeck, ParsedSlide, MergedDeck
from ppt_consolidator.pipeline.merger import SimpleMerger


class TestSimpleMerger:
    """Tests for the SimpleMerger class."""

    def test_merge_returns_merged_deck(self, sample_decks):
        """Test that merge returns a MergedDeck object."""
        merger = SimpleMerger()
        result = merger.merge(sample_decks)
        
        assert isinstance(result, MergedDeck)
        assert len(result.source_decks) == 2
        assert result.merged_slides is not None
        assert len(result.merged_slides) > 0

    def test_merge_preserves_all_slides(self, sample_decks):
        """Test that merge preserves all slides (no filtering)."""
        merger = SimpleMerger()
        result = merger.merge(sample_decks)
        
        total_input_slides = sum(d.total_slides for d in sample_decks)
        total_output_slides = len(result.merged_slides)
        
        assert total_output_slides == total_input_slides

    def test_merge_tracks_source_info(self, sample_decks):
        """Test that merged slides track their source deck and index."""
        merger = SimpleMerger()
        result = merger.merge(sample_decks)
        
        for merged_slide in result.merged_slides:
            assert merged_slide.source_deck in [d.deck_name for d in sample_decks]
            assert merged_slide.source_index >= 0
            assert merged_slide.slide is not None

    def test_dedup_identical_slides(self):
        """Test that identical slides are marked as duplicates."""
        # Create two decks with identical slides
        identical_slide = ParsedSlide(
            index=0,
            title="Same Title",
            content=["Same content"],
            raw_text="Same Title\nSame content"
        )
        
        deck1 = ParsedDeck(
            deck_name="Deck 1",
            file_path="/path/to/deck1.pptx",
            total_slides=1,
            slides=[identical_slide]
        )
        
        deck2 = ParsedDeck(
            deck_name="Deck 2",
            file_path="/path/to/deck2.pptx",
            total_slides=1,
            slides=[identical_slide]
        )
        
        merger = SimpleMerger()
        result = merger.merge([deck1, deck2])
        
        # First slide should not be marked duplicate
        assert not result.merged_slides[0].is_duplicate
        # Second slide should be marked duplicate
        assert result.merged_slides[1].is_duplicate
        # Duplicate count should be 1
        assert result.duplicate_count == 1

    def test_dedup_count_tracked(self, sample_decks):
        """Test that duplicate count is tracked."""
        merger = SimpleMerger()
        result = merger.merge(sample_decks)
        
        # Count duplicates manually
        manual_duplicate_count = sum(1 for s in result.merged_slides if s.is_duplicate)
        
        assert result.duplicate_count == manual_duplicate_count

    def test_dedup_map_created(self):
        """Test that deduplication map is created."""
        slide = ParsedSlide(
            index=0,
            title="Test",
            content=["content"],
            raw_text="Test\ncontent"
        )
        
        deck = ParsedDeck(
            deck_name="Test",
            file_path="/path/to/test.pptx",
            total_slides=1,
            slides=[slide]
        )
        
        merger = SimpleMerger()
        result = merger.merge([deck])
        
        assert len(result.dedup_map) > 0
        assert isinstance(result.dedup_map, dict)

    def test_slide_order_tracked(self, sample_decks):
        """Test that slide order is tracked."""
        merger = SimpleMerger()
        result = merger.merge(sample_decks)
        
        assert len(result.slide_order) == len(result.merged_slides)
        for deck_idx, slide_idx in result.slide_order:
            assert 0 <= deck_idx < len(sample_decks)
            assert slide_idx >= 0

    def test_merger_stats(self):
        """Test that merger provides dedup statistics."""
        slide1 = ParsedSlide(
            index=0,
            title="Slide 1",
            content=["content 1"],
            raw_text="Slide 1\ncontent 1"
        )
        
        slide2 = ParsedSlide(
            index=1,
            title="Slide 2",
            content=["content 2"],
            raw_text="Slide 2\ncontent 2"
        )
        
        deck = ParsedDeck(
            deck_name="Test",
            file_path="/path/to/test.pptx",
            total_slides=2,
            slides=[slide1, slide2]
        )
        
        merger = SimpleMerger()
        result = merger.merge([deck])
        stats = merger.get_dedup_stats()
        
        assert "total_hashes" in stats
        assert "duplicates_found" in stats
        assert stats["total_hashes"] > 0