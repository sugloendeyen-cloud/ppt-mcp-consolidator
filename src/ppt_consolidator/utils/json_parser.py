"""
Shared utility: safely parse JSON from an Anthropic API response.
Designed to be robustly mockable in tests — avoids __getitem__ chaining.
"""

import json


def parse_api_json(response) -> dict | list:
    """
    Extract and parse JSON from an Anthropic messages.create() response.
    Handles optional ```json ... ``` fences.

    Accesses response.content as a sequence, then gets .text via getattr
    so that unittest.mock.MagicMock instances with a list-typed .content
    attribute work correctly in tests.
    """
    content = response.content   # real list in production; real list in tests
    first_block = content[0]     # __getitem__ on a real list → our MagicMock text_block
    raw: str = first_block.text  # .text is set to a real JSON string in our mock
    return parse_json_text(raw)


def parse_json_text(raw: str) -> dict | list:
    """Strip markdown fences from a string then parse as JSON."""
    if not isinstance(raw, str):
        raise TypeError(f"Expected str from API response .text, got {type(raw).__name__}")
    text = raw.strip()
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    return json.loads(text)