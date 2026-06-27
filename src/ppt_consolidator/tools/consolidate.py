"""
MCP Tool: consolidate_presentations
Runs the simplified pipeline: parse → merge → render.
Produces a single merged .pptx with original slide content preserved.
"""

import os
from ppt_consolidator.models.schemas import (
    ParsedDeck, FinalSlide, SlideType, MergedDeck
)
from ppt_consolidator.pipeline.parser import parse_presentations
from ppt_consolidator.pipeline.merger import SimpleMerger
from ppt_consolidator.pipeline.renderer import render_presentation


def consolidate_presentations(
    file_paths: list[str],
    goal: str,
    output_dir: str = "output",
    output_filename: str | None = None,
    relevance_data: dict | None = None,
    outline_data: dict | None = None,
) -> dict:
    """
    Args:
        file_paths: Absolute paths to .pptx files
        goal: User-defined consolidation goal (context/informational)
        output_dir: Directory to write the output .pptx
        output_filename: Optional custom output filename
        relevance_data: Ignored (present for backward compatibility)
        outline_data: Ignored (present for backward compatibility)

    Returns:
        dict with output path and summary
    """
    if not file_paths:
        raise ValueError("No file paths provided.")

    # ── Stage 1: Parse ────────────────────────────────────────────────────────
    decks = parse_presentations(file_paths)
    deck_names = [d.deck_name for d in decks]

    # ── Stage 2: Merge ────────────────────────────────────────────────────────
    merger = SimpleMerger()
    merged_deck = merger.merge(decks)

    # ── Stage 3: Convert to FinalSlides ───────────────────────────────────────
    final_slides = _convert_merged_to_final(merged_deck, deck_names, goal)

    # ── Stage 4: Render ───────────────────────────────────────────────────────
    # Create a minimal presentation object for the renderer
    class MinimalPresentation:
        def __init__(self, title, goal, slides, source_decks):
            self.title = title
            self.goal = goal
            self.slides = slides
            self.source_decks = source_decks

    pres = MinimalPresentation(
        title="Consolidated Presentation",
        goal=goal,
        slides=final_slides,
        source_decks=deck_names,
    )

    output_path = render_presentation(pres, output_dir=output_dir, filename=output_filename)

    # Calculate statistics
    unique_slides_in_input = len(merged_deck.merged_slides) - merged_deck.duplicate_count
    duplicate_slides = merged_deck.duplicate_count
    total_slides_in_output = len(final_slides)

    return {
        "status": "success",
        "output_path": os.path.abspath(output_path),
        "total_slides_in_output": total_slides_in_output,
        "original_total_slides": len(merged_deck.merged_slides),
        "unique_slides_in_input": unique_slides_in_input,
        "duplicate_slides_removed": duplicate_slides,
        "source_decks": deck_names,
        "goal": goal,
    }


def _convert_merged_to_final(merged_deck: MergedDeck, deck_names: list[str], goal: str) -> list[FinalSlide]:
    """
    Convert merged slides to FinalSlide objects suitable for rendering.
    
    This adds:
    - A cover slide with the goal
    - The merged slides with original content preserved
    - Source attribution in speaker notes
    """
    final_slides = []

    # Add cover slide
    cover = FinalSlide(
        slide_type=SlideType.TITLE,
        title="Consolidated Presentation",
        content=[goal],
        source_references=deck_names,
    )
    final_slides.append(cover)

    # Add merged slides (skip duplicates)
    for merged_slide in merged_deck.merged_slides:
        if merged_slide.is_duplicate:
            continue  # Skip duplicate slides

        parsed = merged_slide.slide
        source_ref = f"{merged_slide.source_deck} - Slide {merged_slide.source_index + 1}"

        final = FinalSlide(
            slide_type=SlideType.CONTENT,
            title=parsed.title or f"Slide {merged_slide.source_index + 1}",
            content=parsed.content,
            speaker_notes=parsed.notes,
            source_references=[source_ref],
        )
        final_slides.append(final)

    # Add conclusion slide
    conclusion = FinalSlide(
        slide_type=SlideType.CONCLUSION,
        title="End",
        content=["Consolidated from: " + ", ".join(deck_names)],
        source_references=deck_names,
    )
    final_slides.append(conclusion)

    return final_slides
