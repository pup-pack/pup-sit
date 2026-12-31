"""Exception types."""

from collections.abc import Sequence

__all__ = ["MissingToolsError", "StepError"]


class StepError(Exception):
    """Raised when a required step fails."""

    def __init__(self, command: Sequence[str], code: int) -> None:
        """Initialize the error."""
        super().__init__(f"FAILED (exit {code}): {' '.join(command)}")
        self.code = code


class MissingToolsError(Exception):
    """Raised when the project's environment lacks tools that it needs."""

    def __init__(self, tools: Sequence[str], fix: str) -> None:
        """Initialize the error with the text that explains the fix."""
        super().__init__(
            f"FAILED: This project needs tools that are not installed: "
            f"{', '.join(tools)}\n\n{fix}"
        )
        self.code = 1
