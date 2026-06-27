"""
Utilities for token estimation and text conversion.
"""

from ppt_consolidator.models.schemas import ParsedDeck, ParsedSlide


# Conservative estimates for text-to-token conversion
CHARS_PER_TOKEN = 4


def estimate_tokens(text: str) -> int:
    """Estimate token count using conservative ~4 chars/token ratio."""
    return max(1, len(text) // CHARS_PER_TOKEN)


def deck_to_text(deck: ParsedDeck) -> str:
    """Convert a parsed deck to formatted text representation."""
    lines = [f"=== DECK: {deck.deck_name} ({deck.total_slides} slides) ==="]
    for slide in deck.slides:
        lines.append(f"\n[Slide {slide.index}] {slide.title or '(no title)'}")
        if slide.content:
            lines.extend(f"  - {c}" for c in slide.content)
        if slide.notes:
            lines.append(f"  [Notes]: {slide.notes}")
        extras = []
        if slide.has_images:
            extras.append("has_images")
        if slide.has_charts:
            extras.append("has_charts")
        if slide.has_tables:
            extras.append("has_tables")
        if extras:
            lines.append(f"  [Visual elements: {', '.join(extras)}]")
    return "\n".join(lines)