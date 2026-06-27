from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class SlideType(str, Enum):
    TITLE = "title"
    CONTENT = "content"
    SECTION_HEADER = "section_header"
    TABLE_OF_CONTENTS = "table_of_contents"
    CONCLUSION = "conclusion"
    DIVIDER = "divider"


# --- Parsing Stage ---

class ParsedSlide(BaseModel):
    index: int
    title: Optional[str] = None
    content: list[str] = Field(default_factory=list)   # bullet points / paragraphs
    notes: Optional[str] = None
    has_images: bool = False
    has_charts: bool = False
    has_tables: bool = False
    raw_text: str = ""                                  # full concatenated text


class ParsedDeck(BaseModel):
    deck_name: str
    file_path: str
    total_slides: int
    slides: list[ParsedSlide]


# --- Merge Stage ---

class MergedSlide(BaseModel):
    """A slide in the merged presentation with source tracking."""
    source_deck: str                                    # which deck this came from
    source_index: int                                   # original index in source deck
    slide: ParsedSlide                                  # the actual parsed slide
    is_duplicate: bool = False                          # marked as duplicate of earlier slide


class MergedDeck(BaseModel):
    """Result of merging multiple ParsedDecks."""
    source_decks: list[str]                             # names of source decks in order
    merged_slides: list[MergedSlide]                    # all slides with dedup tracking
    duplicate_count: int = 0                            # number of slides marked as duplicates
    slide_order: list[tuple[int, int]] = Field(        # (deck_index, slide_index) in merged_slides order
        default_factory=list
    )
    dedup_map: dict[str, int] = Field(                  # hash(content) -> first occurrence index
        default_factory=dict
    )


# --- Rendering Stage ---

class FinalSlide(BaseModel):
    """A slide ready for rendering."""
    slide_type: SlideType
    title: str
    content: list[str] = Field(default_factory=list)
    speaker_notes: Optional[str] = None
    section: Optional[str] = None
    source_references: list[str] = Field(default_factory=list)


class SynthesizedPresentation(BaseModel):
    """The complete presentation ready for rendering."""
    title: str
    goal: str
    slides: list[FinalSlide]
    source_decks: list[str] = Field(default_factory=list)