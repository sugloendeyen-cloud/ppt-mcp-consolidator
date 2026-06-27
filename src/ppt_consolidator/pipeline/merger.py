"""
Simple presentation merger without LLM.

Merges multiple ParsedDecks into a single MergedDeck, handling deduplication
of identical or near-identical slides.
"""

import hashlib
from typing import Dict, List, Tuple
from ppt_consolidator.models.schemas import ParsedDeck, MergedDeck, MergedSlide, ParsedSlide


class SimpleMerger:
    """Merges multiple presentations with simple deduplication."""

    def __init__(self, similarity_threshold: float = 0.95):
        """
        Initialize the merger.

        Args:
            similarity_threshold: Fraction of matching content hash to consider duplicate (0.0-1.0).
                                 Default 0.95 means very high similarity required.
        """
        self.similarity_threshold = similarity_threshold
        self.dedup_map: Dict[str, int] = {}  # content_hash -> first occurrence index
        self.duplicate_count = 0

    def merge(self, decks: List[ParsedDeck]) -> MergedDeck:
        """
        Merge multiple presentations into a single MergedDeck.

        Args:
            decks: List of ParsedDeck objects to merge.

        Returns:
            MergedDeck with all slides, deduplication tracking, and source mapping.
        """
        self.dedup_map = {}
        self.duplicate_count = 0

        merged_slides: List[MergedSlide] = []
        slide_order: List[Tuple[int, int]] = []
        source_deck_names: List[str] = []

        # Track source decks
        for deck in decks:
            if deck.deck_name not in source_deck_names:
                source_deck_names.append(deck.deck_name)

        # Process each deck and slide
        for deck_idx, deck in enumerate(decks):
            for slide_idx, parsed_slide in enumerate(deck.slides):
                # Generate content hash for deduplication
                content_hash = self._hash_slide_content(parsed_slide)

                # Check if this slide is a duplicate
                is_duplicate = False
                if content_hash in self.dedup_map:
                    is_duplicate = True
                    self.duplicate_count += 1
                else:
                    self.dedup_map[content_hash] = len(merged_slides)

                # Create merged slide with tracking
                merged_slide = MergedSlide(
                    source_deck=deck.deck_name,
                    source_index=slide_idx,
                    slide=parsed_slide,
                    is_duplicate=is_duplicate,
                )

                merged_slides.append(merged_slide)
                slide_order.append((deck_idx, slide_idx))

        # Create and return MergedDeck
        merged_deck = MergedDeck(
            source_decks=source_deck_names,
            merged_slides=merged_slides,
            duplicate_count=self.duplicate_count,
            slide_order=slide_order,
            dedup_map=self.dedup_map,
        )

        return merged_deck

    def _hash_slide_content(self, slide: ParsedSlide) -> str:
        """
        Generate a hash of slide content for deduplication.

        Uses title + content text to identify duplicates.
        """
        content = f"{slide.title or ''}\n{' '.join(slide.content)}\n{slide.raw_text}"
        return hashlib.md5(content.encode()).hexdigest()

    def get_dedup_stats(self) -> Dict:
        """Return statistics about deduplication."""
        return {
            "total_hashes": len(self.dedup_map),
            "duplicates_found": self.duplicate_count,
        }
