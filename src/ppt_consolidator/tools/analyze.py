"""
MCP Tool: analyze_presentations
Parses all provided PPT files.
Returns structured slide data for inspection before consolidating.
"""

from ppt_consolidator.pipeline.parser import parse_presentations


def analyze_presentations(file_paths: list[str], goal: str) -> dict:
    """
    Args:
        file_paths: Absolute paths to .pptx files
        goal: User-defined consolidation goal / context (informational)

    Returns:
        dict with parsing summary
    """
    if not file_paths:
        raise ValueError("No file paths provided.")
    if not goal or not goal.strip():
        raise ValueError("Goal prompt cannot be empty.")

    # Parse all decks
    decks = parse_presentations(file_paths)

    # Build response with parsed slide data
    per_deck_summary = {}
    total_slides = 0
    for deck in decks:
        per_deck_summary[deck.deck_name] = {
            "file_path": deck.file_path,
            "total_slides": deck.total_slides,
            "slides": [
                {
                    "index": s.index,
                    "title": s.title,
                    "has_images": s.has_images,
                    "has_charts": s.has_charts,
                    "has_tables": s.has_tables,
                }
                for s in deck.slides
            ],
        }
        total_slides += deck.total_slides

    return {
        "status": "success",
        "goal": goal,
        "decks_analyzed": len(decks),
        "total_input_slides": total_slides,
        "per_deck_summary": per_deck_summary,
        # Serialize ParsedDecks for downstream tools
        "_parsed_decks": [d.model_dump() for d in decks],
    }
