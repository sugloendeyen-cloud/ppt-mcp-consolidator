"""
MCP Tool: preview_structure
Preview the merge structure without rendering a .pptx file.
Shows slide order, deduplication info, and sources.
"""

from ppt_consolidator.models.schemas import ParsedDeck
from ppt_consolidator.pipeline.parser import parse_presentations
from ppt_consolidator.pipeline.merger import SimpleMerger


def preview_structure(file_paths: list[str], goal: str, relevance_data: dict | None = None) -> dict:
    """
    Args:
        file_paths: Absolute paths to .pptx files
        goal: User-defined consolidation goal (informational)
        relevance_data: Ignored (present for backward compatibility)

    Returns:
        dict with merge preview structure
    """
    # Parse all decks
    decks = parse_presentations(file_paths)

    # Merge with deduplication
    merger = SimpleMerger()
    merged_deck = merger.merge(decks)

    # Build preview response
    slides_preview = []
    for i, merged_slide in enumerate(merged_deck.merged_slides):
        slides_preview.append({
            "merged_index": i,
            "source_deck": merged_slide.source_deck,
            "source_index": merged_slide.source_index,
            "title": merged_slide.slide.title,
            "is_duplicate": merged_slide.is_duplicate,
            "has_visuals": any([
                merged_slide.slide.has_images,
                merged_slide.slide.has_charts,
                merged_slide.slide.has_tables,
            ]),
        })

    deck_summary = {}
    for deck in decks:
        deck_summary[deck.deck_name] = {
            "file_path": deck.file_path,
            "total_slides": deck.total_slides,
        }

    return {
        "status": "success",
        "goal": goal,
        "source_decks": merged_deck.source_decks,
        "total_slides_merged": len(merged_deck.merged_slides),
        "duplicate_slides_found": merged_deck.duplicate_count,
        "unique_slides": len(merged_deck.merged_slides) - merged_deck.duplicate_count,
        "slide_order": slides_preview,
        "deck_summary": deck_summary,
        # Pass-through for consolidate tool
        "_merged_deck": merged_deck.model_dump(),
        "_parsed_decks": [d.model_dump() for d in decks],
    }
