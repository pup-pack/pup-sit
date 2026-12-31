"""Terminal reporting."""

from collections.abc import Sequence

__all__ = ["print_done", "print_note", "print_skipped", "print_step"]

# WHY: Flush each line so it appears before the output of the command it describes.


def print_step(command: Sequence[str]) -> None:
    """Print the command about to run."""
    print(f"\n[pup-sit] {' '.join(command)}", flush=True)


def print_note(note: str) -> None:
    """Print a problem that does not stop the remaining steps."""
    print(f"[pup-sit] NOTE: {note}", flush=True)


def print_skipped(reason: str) -> None:
    """Print why a step was skipped."""
    print(f"\n[pup-sit] SKIPPED: {reason}", flush=True)


def print_done() -> None:
    """Print the final message."""
    print(
        "\n[pup-sit] Done. Review all changes before committing and pushing.",
        flush=True,
    )
