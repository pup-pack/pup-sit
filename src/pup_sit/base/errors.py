"""Exception types."""

from collections.abc import Sequence

__all__ = ["StepError"]


class StepError(Exception):
    """Raised when a required step fails."""

    def __init__(self, command: Sequence[str], code: int) -> None:
        """Initialize the error."""
        super().__init__(f"FAILED (exit {code}): {' '.join(command)}")
        self.code = code
