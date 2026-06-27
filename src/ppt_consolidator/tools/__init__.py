"""
ppt-consolidator-mcp
MCP server that consolidates multiple .pptx presentations into one.
"""

__version__ = "0.1.0"

from ppt_consolidator.tools.analyze import analyze_presentations
from ppt_consolidator.tools.preview import preview_structure
from ppt_consolidator.tools.consolidate import consolidate_presentations

__all__ = [
    "analyze_presentations",
    "preview_structure",
    "consolidate_presentations",
]