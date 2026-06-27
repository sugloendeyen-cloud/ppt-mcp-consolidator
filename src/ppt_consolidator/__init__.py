"""
ppt-consolidator-mcp
MCP server that consolidates multiple PPT files into one.
"""

from ppt_consolidator.models import (
    SlideType,
    ParsedSlide,
    ParsedDeck,
    MergedSlide,
    MergedDeck,
    FinalSlide,
    SynthesizedPresentation,
)
from ppt_consolidator.pipeline import (
    parse_presentation,
    parse_presentations,
    SimpleMerger,
    render_presentation,
)
from ppt_consolidator.tools import (
    analyze_presentations,
    preview_structure,
    consolidate_presentations,
)
from ppt_consolidator.utils import (
    estimate_tokens,
    deck_to_text,
    Colors,
    Fonts,
    FontSizes,
    Margins,
)

__version__ = "0.1.0"

__all__ = [
    "SlideType",
    "ParsedSlide",
    "ParsedDeck",
    "MergedSlide",
    "MergedDeck",
    "FinalSlide",
    "SynthesizedPresentation",
    "parse_presentation",
    "parse_presentations",
    "SimpleMerger",
    "render_presentation",
    "analyze_presentations",
    "preview_structure",
    "consolidate_presentations",
    "estimate_tokens",
    "deck_to_text",
    "Colors",
    "Fonts",
    "FontSizes",
    "Margins",
]