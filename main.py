"""Command-line entry point for scanning a codebase for indexable source files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.ingestion.scanner import DEFAULT_MAX_FILE_SIZE_BYTES, scan_codebase


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser.

    Returns:
        Configured ArgumentParser for the scanner entry point.
    """
    parser = argparse.ArgumentParser(description="Scan a codebase and list source files worth indexing.")
    parser.add_argument("root_path", help="Root directory of the codebase to scan")
    parser.add_argument(
        "--max-size-bytes",
        type=int,
        default=DEFAULT_MAX_FILE_SIZE_BYTES,
        help=f"Skip files larger than this size in bytes (default: {DEFAULT_MAX_FILE_SIZE_BYTES})",
    )
    parser.add_argument(
        "--no-gitignore",
        action="store_true",
        help="Do not apply the root .gitignore file",
    )
    parser.add_argument(
        "--ext",
        action="append",
        dest="extensions",
        help="Allowed file extension (repeatable, e.g. --ext .py --ext .ts). Defaults to built-in source-code allowlist.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the scanner CLI.

    Args:
        argv: Optional argument list (used for testing); defaults to sys.argv when None.

    Returns:
        Process exit code (0 on success, non-zero on error).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        files = scan_codebase(
            Path(args.root_path),
            allowed_extensions=args.extensions,
            max_file_size_bytes=args.max_size_bytes,
            respect_gitignore=not args.no_gitignore,
        )
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        parser.exit(status=2, message=f"error: {exc}\n")

    print(json.dumps(files, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
