"""Command modules.

Each command module exposes a stable run(...) -> int entry point.

The CLI parser lives in pup_sit.cli.
Behavior lives here.
"""

from pup_sit.commands import sit

__all__ = ["sit"]
