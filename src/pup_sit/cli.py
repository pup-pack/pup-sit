"""Command-line interface for pup-sit.

This module parses arguments and dispatches project setup behavior.

Commands:
uv run pup-sit
uv run pup-sit --write

Equivalent uvx usage after release:
uvx pup-sit@latest
uvx pup-sit@latest --write
"""

import argparse
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
import sys

from pup_core.base.errors import PupCoreError

from pup_sit.commands import sit

__all__ = ["build_parser", "main"]


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="pup-sit",
        description=(
            "Get a Python project situated for push or release: update and "
            "sync dependencies, run Git hooks, type check, test, and build docs."
        ),
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {version('pup-sit')}",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help=(
            "Project root to situate. Defaults to the nearest parent "
            "directory containing .git, or the current directory."
        ),
    )

    parser.add_argument(
        "--write",
        action="store_true",
        help=(
            "Run the commands and change files. Without this flag, "
            "pup-sit performs a dry run only and lists the commands."
        ),
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command-line interface.

    Args:
        argv: Optional command-line arguments. If None, uses sys.argv.

    Returns:
        Exit code from the sit command.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # WHY: A mistake such as a wrong path should give one clear line, not a traceback.
    try:
        return sit.run(root=args.root, write=args.write)
    except (PupCoreError, OSError, ValueError, RuntimeError) as exc:
        print(f"[pup-sit] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
