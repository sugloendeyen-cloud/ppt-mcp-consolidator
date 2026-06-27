"""
Tests for the renderer module.
Verifies .pptx output structure, slide counts, content presence,
and speaker notes — no AI calls required.
"""

import os
import tempfile
import pytest
from pptx import Presentation

from ppt_consolidator.pipeline.renderer import render_presentation
from ppt_consolidator.models.schemas import SlideType


class TestRenderPresentation:
    def test_creates_pptx_file(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        assert os.path.exists(out)
        assert out.endswith(".pptx")

    def test_correct_slide_count(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        prs = Presentation(out)
        assert len(prs.slides) == len(sample_synthesized.slides)

    def test_output_filename_sanitized(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        filename = os.path.basename(out)
        # No path separators or problematic chars
        assert "/" not in filename
        assert filename.endswith(".pptx")

    def test_custom_filename(self, sample_synthesized, tmp_path):
        out = render_presentation(
            sample_synthesized,
            output_dir=str(tmp_path),
            filename="my_custom_output.pptx",
        )
        assert os.path.basename(out) == "my_custom_output.pptx"

    def test_cover_slide_contains_title(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        prs = Presentation(out)
        cover = prs.slides[0]
        all_text = " ".join(
            shape.text_frame.text for shape in cover.shapes if shape.has_text_frame
        )
        assert sample_synthesized.title in all_text

    def test_all_slides_have_text(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        prs = Presentation(out)
        for i, slide in enumerate(prs.slides):
            texts = [
                shape.text_frame.text.strip()
                for shape in slide.shapes
                if shape.has_text_frame
            ]
            non_empty = [t for t in texts if t]
            assert non_empty, f"Slide {i + 1} has no text content"

    def test_speaker_notes_written(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        prs = Presentation(out)

        slides_with_notes = [
            s for s in sample_synthesized.slides if s.speaker_notes
        ]
        assert slides_with_notes, "Fixture has no slides with speaker notes"

        # Verify at least the first noted slide has notes in the output
        first_noted_idx = next(
            i for i, s in enumerate(sample_synthesized.slides) if s.speaker_notes
        )
        pptx_slide = prs.slides[first_noted_idx]
        notes_text = pptx_slide.notes_slide.notes_text_frame.text
        assert notes_text.strip(), f"Slide {first_noted_idx + 1} should have speaker notes"

    def test_content_bullets_present(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        prs = Presentation(out)

        # Find the first content slide in the fixture
        content_idx = next(
            i for i, s in enumerate(sample_synthesized.slides)
            if s.slide_type == SlideType.CONTENT and s.content
        )
        pptx_slide = prs.slides[content_idx]
        all_text = " ".join(
            shape.text_frame.text for shape in pptx_slide.shapes if shape.has_text_frame
        )
        # At least one bullet from the fixture should appear
        fixture_slide = sample_synthesized.slides[content_idx]
        keyword = fixture_slide.content[0].split()[0]  # first word of first bullet
        assert keyword in all_text

    def test_output_dir_created_if_missing(self, sample_synthesized, tmp_path):
        nested = str(tmp_path / "nested" / "output")
        out = render_presentation(sample_synthesized, output_dir=nested)
        assert os.path.exists(out)

    def test_source_references_in_footer(self, sample_synthesized, tmp_path):
        out = render_presentation(sample_synthesized, output_dir=str(tmp_path))
        prs = Presentation(out)

        # Find a content slide that has source references
        ref_idx = next(
            (i for i, s in enumerate(sample_synthesized.slides)
             if s.slide_type == SlideType.CONTENT and s.source_references),
            None,
        )
        if ref_idx is None:
            pytest.skip("No content slides with source_references in fixture")

        pptx_slide = prs.slides[ref_idx]
        all_text = " ".join(
            shape.text_frame.text for shape in pptx_slide.shapes if shape.has_text_frame
        )
        assert "Sources" in all_text or "Slide" in all_text


class TestRenderSlideTypes:
    """Verify each slide type renders without error and produces output."""

    @pytest.mark.parametrize("slide_type", [
        SlideType.TITLE,
        SlideType.TABLE_OF_CONTENTS,
        SlideType.SECTION_HEADER,
        SlideType.CONTENT,
        SlideType.CONCLUSION,
    ])
    def test_slide_type_renders(self, sample_synthesized, tmp_path, slide_type):
        from ppt_consolidator.models.schemas import FinalSlide, SynthesizedPresentation

        single_slide = SynthesizedPresentation(
            title="Test",
            goal="test",
            source_decks=["DeckA"],
            slides=[
                FinalSlide(
                    slide_type=slide_type,
                    title=f"Test {slide_type.value} slide",
                    content=["Point one", "Point two"],
                    section="Test Section",
                    speaker_notes="Test notes.",
                    source_references=["DeckA - Slide 1"],
                )
            ],
        )
        out = render_presentation(single_slide, output_dir=str(tmp_path),
                                   filename=f"test_{slide_type.value}.pptx")
        prs = Presentation(out)
        assert len(prs.slides) == 1