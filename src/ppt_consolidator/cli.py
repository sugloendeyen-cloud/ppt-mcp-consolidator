#!/usr/bin/env python3
"""
CLI for local testing of the PPT consolidator pipeline.
Bypasses MCP transport — calls tool functions directly.

Usage:
    python -m ppt_consolidator.cli analyze   --files a.pptx b.pptx --goal "..."
    python -m ppt_consolidator.cli preview   --files a.pptx b.pptx --goal "..."
    python -m ppt_consolidator.cli run       --files a.pptx b.pptx --goal "..." [--out ./output]
    python -m ppt_consolidator.cli full      --files a.pptx b.pptx --goal "..." [--out ./output]
                                              (analyze → preview → confirm → run)
"""

import argparse
import json
import os
import sys
from pathlib import Path

from ppt_consolidator.tools.analyze import analyze_presentations
from ppt_consolidator.tools.preview import preview_structure
from ppt_consolidator.tools.consolidate import consolidate_presentations


# ── Helpers ───────────────────────────────────────────────────────────────────


def _validate_files(file_paths: list[str]) -> list[str]:
    resolved = []
    for fp in file_paths:
        p = Path(fp)
        if not p.exists():
            print(f"ERROR: File not found: {fp}", file=sys.stderr)
            sys.exit(1)
        if p.suffix.lower() != ".pptx":
            print(f"ERROR: Not a .pptx file: {fp}", file=sys.stderr)
            sys.exit(1)
        resolved.append(str(p.resolve()))
    return resolved


def _print_json(data: dict):
    # Strip large internal pass-through fields from display
    display = {k: v for k, v in data.items() if not k.startswith("_")}
    print(json.dumps(display, indent=2))


def _confirm(prompt: str) -> bool:
    try:
        answer = input(f"\n{prompt} [y/N] ").strip().lower()
        return answer in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        return False


# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_analyze(args):
    files = _validate_files(args.files)
    print(f"\nAnalyzing {len(files)} presentation(s)...\n")
    result = analyze_presentations(file_paths=files, goal=args.goal)
    _print_json(result)

    if args.save:
        out = Path(args.save)
        out.write_text(json.dumps(result, indent=2))
        print(f"\nSaved to: {out}")


def cmd_preview(args):
    files = _validate_files(args.files)
    relevance_data = None

    if args.relevance_file:
        relevance_data = json.loads(Path(args.relevance_file).read_text())
        print(f"Loaded relevance data from: {args.relevance_file}")

    print(f"\nGenerating merge preview...\n")
    result = preview_structure(
        file_paths=files,
        goal=args.goal,
        relevance_data=relevance_data,
    )
    _print_json(result)

    if args.save:
        out = Path(args.save)
        out.write_text(json.dumps(result, indent=2))
        print(f"\nSaved to: {out}")


def cmd_run(args):
    files = _validate_files(args.files)

    relevance_data = None
    outline_data = None

    if args.relevance_file:
        raw = json.loads(Path(args.relevance_file).read_text())
        relevance_data = raw.get("_relevance_data", raw)

    if args.outline_file:
        raw = json.loads(Path(args.outline_file).read_text())
        outline_data = raw.get("_outline_data", raw)

    print(f"\nConsolidating {len(files)} presentation(s)...\n")
    result = consolidate_presentations(
        file_paths=files,
        goal=args.goal,
        output_dir=args.out,
        output_filename=args.filename,
        relevance_data=relevance_data,
        outline_data=outline_data,
    )
    _print_json(result)
    print(f"\n✓ Output written to: {result['output_path']}")


def cmd_full(args):
    """Interactive end-to-end: analyze → preview → confirm → consolidate."""
    files = _validate_files(args.files)

    # Step 1 — Analyze
    print(f"\n[1/3] Analyzing {len(files)} presentation(s)...\n")
    analysis = analyze_presentations(file_paths=files, goal=args.goal)
    _print_json(analysis)

    if not _confirm("[2/3] Generate merge preview?"):
        sys.exit(0)

    # Step 2 — Preview
    print("\nGenerating merge preview...\n")
    preview = preview_structure(
        file_paths=files,
        goal=args.goal,
        relevance_data=analysis.get("_parsed_decks"),
    )
    _print_json(preview)

    if not _confirm("[3/3] Build the consolidated .pptx?"):
        print("Aborted.")
        sys.exit(0)

    # Step 3 — Consolidate
    print(f"\nBuilding presentation → {args.out}/\n")
    result = consolidate_presentations(
        file_paths=files,
        goal=args.goal,
        output_dir=args.out,
        output_filename=args.filename,
        relevance_data=analysis.get("_parsed_decks"),
        outline_data=preview.get("_merged_deck"),
    )
    _print_json(result)
    print(f"\n✓ Done! Output: {result['output_path']}")
    print(f"  Total slides: {result['total_slides_in_output']} | Duplicates removed: {result['duplicate_slides_removed']}")


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ppt-consolidator",
        description="Consolidate multiple .pptx files into one",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Shared arguments
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--files", nargs="+", required=True, metavar="FILE",
                        help="Paths to .pptx input files")
    shared.add_argument("--goal", required=True,
                        help="Consolidation context/goal")

    # analyze
    p_analyze = subparsers.add_parser("analyze", parents=[shared],
                                       help="Parse and extract slide content")
    p_analyze.add_argument("--save", metavar="FILE",
                            help="Save full JSON result (including _relevance_data) to file")
    p_analyze.set_defaults(func=cmd_analyze)

    # preview
    p_preview = subparsers.add_parser("preview", parents=[shared],
                                       help="Preview the merge structure")
    p_preview.add_argument("--relevance-file", metavar="FILE",
                            help="JSON file from a prior analyze --save run")
    p_preview.add_argument("--save", metavar="FILE",
                            help="Save full JSON result (including _outline_data) to file")
    p_preview.set_defaults(func=cmd_preview)

    # run
    p_run = subparsers.add_parser("run", parents=[shared],
                                   help="Full consolidation — produce .pptx output")
    p_run.add_argument("--out", default="output", metavar="DIR",
                        help="Output directory (default: ./output)")
    p_run.add_argument("--filename", metavar="NAME",
                        help="Custom output filename (optional)")
    p_run.add_argument("--relevance-file", metavar="FILE",
                        help="Pre-computed relevance JSON from analyze --save")
    p_run.add_argument("--outline-file", metavar="FILE",
                        help="Pre-computed outline JSON from preview --save")
    p_run.set_defaults(func=cmd_run)

    # full (interactive)
    p_full = subparsers.add_parser("full", parents=[shared],
                                    help="Interactive end-to-end: analyze → preview → run")
    p_full.add_argument("--out", default="output", metavar="DIR",
                         help="Output directory (default: ./output)")
    p_full.add_argument("--filename", metavar="NAME",
                         help="Custom output filename (optional)")
    p_full.set_defaults(func=cmd_full)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()