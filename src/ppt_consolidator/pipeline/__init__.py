from ppt_consolidator.pipeline.parser import parse_presentation, parse_presentations
from ppt_consolidator.pipeline.merger import SimpleMerger
from ppt_consolidator.pipeline.renderer import render_presentation

__all__ = [
    "parse_presentation",
    "parse_presentations",
    "SimpleMerger",
    "render_presentation",
]