"""
Tests for the MCP tool layer (analyze, preview, consolidate).
No LLM API calls — tests work directly with simplified pipeline.
"""

import json
import os
import pytest

from ppt_consolidator.tools.analyze import analyze_presentations
from ppt_consolidator.tools.preview import preview_structure
from ppt_consolidator.tools.consolidate import consolidate_presentations


# ── analyze_presentations ─────────────────────────────────────────────────────

class TestAnalyzePresentations:
    """Test the analyze tool returns parsed slide data."""

    def test_basic_response_shape(self, tmp_pptx_factory):
        """Test that analyze returns expected fields."""
        pptx_path = tmp_pptx_factory([
            {"title": "Overview", "content": "Revenue up 15%"},
            {"title": "Regional", "content": "APAC leads"},
        ])

        result = analyze_presentations(file_paths=[pptx_path], goal="Executive summary")

        assert "status" in result
        assert result["status"] == "success"
        assert "goal" in result
        assert result["goal"] == "Executive summary"
        assert "decks_analyzed" in result
        assert result["decks_analyzed"] == 1
        assert "total_input_slides" in result
        assert result["total_input_slides"] == 2
        assert "per_deck_summary" in result
        assert "_parsed_decks" in result

    def test_parsed_decks_serializable(self, tmp_pptx_factory):
        """Test that _parsed_decks can be serialized to JSON."""
        pptx_path = tmp_pptx_factory([{"title": "Test", "content": "Body"}])

        result = analyze_presentations(file_paths=[pptx_path], goal="test")

        # Should be able to serialize the result
        json_str = json.dumps(result)
        assert len(json_str) > 0

    def test_empty_file_list_raises(self):
        """Test that empty file list raises ValueError."""
        with pytest.raises(ValueError, match="No file paths"):
            analyze_presentations(file_paths=[], goal="anything")

    def test_empty_goal_raises(self):
        """Test that empty goal raises ValueError."""
        with pytest.raises(ValueError, match="Goal prompt"):
            analyze_presentations(file_paths=["/tmp/fake.pptx"], goal="  ")

    def test_missing_file_raises(self):
        """Test that missing file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            analyze_presentations(file_paths=["/no/such/file.pptx"], goal="test")

    def test_multiple_decks(self, tmp_pptx_factory):
        """Test analyzing multiple presentations."""
        deck1 = tmp_pptx_factory([
            {"title": "Deck1-Slide1", "content": "Content1"},
            {"title": "Deck1-Slide2", "content": "Content2"},
        ])
        deck2 = tmp_pptx_factory([
            {"title": "Deck2-Slide1", "content": "Content3"},
        ])

        result = analyze_presentations(file_paths=[deck1, deck2], goal="Merge test")

        assert result["decks_analyzed"] == 2
        assert result["total_input_slides"] == 3


# ── preview_structure ─────────────────────────────────────────────────────────

class TestPreviewStructure:
    """Test the preview tool shows merge structure."""

    def test_basic_response_shape(self, tmp_pptx_factory):
        """Test that preview returns merge structure."""
        pptx_path = tmp_pptx_factory([
            {"title": "Slide1", "content": "Content1"},
            {"title": "Slide2", "content": "Content2"},
        ])

        result = preview_structure(file_paths=[pptx_path], goal="test merge")

        assert "status" in result
        assert result["status"] == "success"
        assert "goal" in result
        assert "source_decks" in result
        assert "total_slides_merged" in result
        assert "duplicate_slides_found" in result
        assert "unique_slides" in result
        assert "slide_order" in result
        assert "deck_summary" in result

    def test_slide_order_details(self, tmp_pptx_factory):
        """Test that slide order contains source tracking info."""
        pptx_path = tmp_pptx_factory([
            {"title": "Slide1", "content": "Content1"},
            {"title": "Slide2", "content": "Content2"},
        ])

        result = preview_structure(file_paths=[pptx_path], goal="test")

        assert len(result["slide_order"]) == 2
        for slide_info in result["slide_order"]:
            assert "merged_index" in slide_info
            assert "source_deck" in slide_info
            assert "source_index" in slide_info
            assert "title" in slide_info
            assert "is_duplicate" in slide_info

    def test_duplicate_detection(self, tmp_pptx_factory):
        """Test that duplicate slides are detected."""
        # Create two decks with identical slide
        identical_slide = {"title": "Same Title", "content": "Same content"}
        deck1 = tmp_pptx_factory([identical_slide, {"title": "Unique1", "content": "U1"}])
        deck2 = tmp_pptx_factory([identical_slide, {"title": "Unique2", "content": "U2"}])

        result = preview_structure(file_paths=[deck1, deck2], goal="test dedup")

        # Should detect at least one duplicate
        assert result["duplicate_slides_found"] >= 1
        # First occurrence should not be marked as duplicate
        assert not result["slide_order"][0]["is_duplicate"]
        # At least one later slide should be marked as duplicate
        duplicates = [s for s in result["slide_order"] if s["is_duplicate"]]
        assert len(duplicates) >= 1

    def test_merged_deck_serializable(self, tmp_pptx_factory):
        """Test that _merged_deck is serializable."""
        pptx_path = tmp_pptx_factory([{"title": "Test", "content": "Body"}])

        result = preview_structure(file_paths=[pptx_path], goal="test")

        json_str = json.dumps(result)
        assert len(json_str) > 0


# ── consolidate_presentations ─────────────────────────────────────────────────

class TestConsolidatePresentations:
    """Test the consolidate tool produces PPTX output."""

    def test_empty_file_list_raises(self):
        """Test that empty file list raises ValueError."""
        with pytest.raises(ValueError, match="No file paths"):
            consolidate_presentations(file_paths=[], goal="test")

    def test_produces_pptx_output(self, tmp_pptx_factory, tmp_path):
        """Test that consolidate produces a PPTX file."""
        pptx_path = tmp_pptx_factory([
            {"title": "Overview", "content": "Revenue up 15%"},
            {"title": "Roadmap", "content": "v2.0 launches Q2"},
        ])

        result = consolidate_presentations(
            file_paths=[pptx_path],
            goal="Executive summary",
            output_dir=str(tmp_path),
        )

        assert result["status"] == "success"
        assert os.path.exists(result["output_path"])
        assert result["output_path"].endswith(".pptx")
        assert result["total_slides_in_output"] > 0
        assert "source_decks" in result

    def test_custom_output_filename(self, tmp_pptx_factory, tmp_path):
        """Test that custom filename is respected."""
        pptx_path = tmp_pptx_factory([{"title": "Test", "content": "Body"}])

        result = consolidate_presentations(
            file_paths=[pptx_path],
            goal="test",
            output_dir=str(tmp_path),
            output_filename="my_custom_deck.pptx",
        )

        assert "my_custom_deck.pptx" in result["output_path"]
        assert os.path.exists(result["output_path"])

    def test_multiple_source_decks(self, tmp_pptx_factory, tmp_path):
        """Test consolidating multiple source decks."""
        deck1 = tmp_pptx_factory([
            {"title": "Deck1-1", "content": "Content1"},
            {"title": "Deck1-2", "content": "Content2"},
        ])
        deck2 = tmp_pptx_factory([
            {"title": "Deck2-1", "content": "Content3"},
        ])

        result = consolidate_presentations(
            file_paths=[deck1, deck2],
            goal="Merge multiple decks",
            output_dir=str(tmp_path),
        )

        assert result["status"] == "success"
        assert len(result["source_decks"]) == 2
        assert result["total_slides_in_output"] > 0

    def test_preserves_all_slides(self, tmp_pptx_factory, tmp_path):
        """Test that all slides from source are preserved (no filtering)."""
        pptx_path = tmp_pptx_factory([
            {"title": "Slide1", "content": "Content1"},
            {"title": "Slide2", "content": "Content2"},
            {"title": "Slide3", "content": "Content3"},
        ])

        result = consolidate_presentations(
            file_paths=[pptx_path],
            goal="test",
            output_dir=str(tmp_path),
        )

        # Output should have at least 3 content slides + cover + conclusion
        # (consolidate adds cover and conclusion slides)
        assert result["total_slides_in_output"] >= 3

    def test_output_path_absolute(self, tmp_pptx_factory, tmp_path):
        """Test that output path is absolute."""
        pptx_path = tmp_pptx_factory([{"title": "Test", "content": "Body"}])

        result = consolidate_presentations(
            file_paths=[pptx_path],
            goal="test",
            output_dir=str(tmp_path),
        )

        assert os.path.isabs(result["output_path"])
