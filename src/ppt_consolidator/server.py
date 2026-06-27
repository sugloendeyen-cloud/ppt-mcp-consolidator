"""
MCP Server entry point.
Registers all three tools and handles stdio transport.
"""

import json
import sys
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

from ppt_consolidator.tools.analyze import analyze_presentations
from ppt_consolidator.tools.preview import preview_structure
from ppt_consolidator.tools.consolidate import consolidate_presentations

server = Server("ppt-consolidator")


# ── Tool definitions ──────────────────────────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="analyze_presentations",
            description=(
                "Parse and analyze multiple .pptx files. "
                "Extracts slide content, speaker notes, and visual information. "
                "Call this first to understand what content exists before consolidating."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Absolute paths to .pptx files to analyze",
                    },
                    "goal": {
                        "type": "string",
                        "description": "The consolidation goal — what the merged deck should achieve",
                    },
                },
                "required": ["file_paths", "goal"],
            },
        ),
        types.Tool(
            name="preview_structure",
            description=(
                "Preview the merge structure for consolidation without rendering a file. "
                "Shows how slides will be ordered and indicates duplicate slides. "
                "Use this to review the consolidation plan before building the final file."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Absolute paths to .pptx files",
                    },
                    "goal": {
                        "type": "string",
                        "description": "The consolidation goal",
                    },
                    "relevance_data": {
                        "type": "object",
                        "description": "Pre-computed relevance result from analyze_presentations (_relevance_data field)",
                        "nullable": True,
                    },
                },
                "required": ["file_paths", "goal"],
            },
        ),
        types.Tool(
            name="consolidate_presentations",
            description=(
                "Run the consolidation pipeline: parse → merge → render. "
                "Produces a single merged .pptx with deduplicated content and original slide text preserved. "
                "Pass relevance_data from earlier tool calls to reuse prior parsing work."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Absolute paths to .pptx files",
                    },
                    "goal": {
                        "type": "string",
                        "description": "The consolidation goal",
                    },
                    "output_dir": {
                        "type": "string",
                        "description": "Directory to write the output .pptx (default: 'output')",
                    },
                    "output_filename": {
                        "type": "string",
                        "description": "Optional custom filename for the output .pptx",
                        "nullable": True,
                    },
                    "relevance_data": {
                        "type": "object",
                        "description": "Pre-computed relevance from analyze_presentations",
                        "nullable": True,
                    },
                    "outline_data": {
                        "type": "object",
                        "description": "Pre-computed outline from preview_structure",
                        "nullable": True,
                    },
                },
                "required": ["file_paths", "goal"],
            },
        ),
    ]


# ── Tool handlers ─────────────────────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "analyze_presentations":
            result = analyze_presentations(
                file_paths=arguments["file_paths"],
                goal=arguments["goal"],
            )

        elif name == "preview_structure":
            result = preview_structure(
                file_paths=arguments["file_paths"],
                goal=arguments["goal"],
                relevance_data=arguments.get("relevance_data"),
            )

        elif name == "consolidate_presentations":
            result = consolidate_presentations(
                file_paths=arguments["file_paths"],
                goal=arguments["goal"],
                output_dir=arguments.get("output_dir", "output"),
                output_filename=arguments.get("output_filename"),
                relevance_data=arguments.get("relevance_data"),
                outline_data=arguments.get("outline_data"),
            )

        else:
            raise ValueError(f"Unknown tool: {name}")

        return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

    except Exception as e:
        error_payload = {"error": str(e), "tool": name}
        return [types.TextContent(type="text", text=json.dumps(error_payload, indent=2))]


# ── Entry point ───────────────────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def run():
    asyncio.run(main())


if __name__ == "__main__":
    run()