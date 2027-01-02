"""Run the external commands that situate a project."""

from collections.abc import Generator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
import os
from pathlib import Path
import shutil
import subprocess

from pup_sit.base.errors import StepError
from pup_sit.write_terminal import print_note, print_planned, print_step

__all__ = [
    "preview_commands",
    "read_command",
    "report_only",
    "require_programs",
    "run_command",
    "run_required",
]


# WHY: Every step goes through run_command, so this one setting
#      guarantees that a dry run cannot start any of them.
_PREVIEW: ContextVar[bool] = ContextVar("preview", default=False)


@contextmanager
def preview_commands() -> Generator[None]:
    """List commands instead of running them."""
    token = _PREVIEW.set(True)
    try:
        yield
    finally:
        _PREVIEW.reset(token)


def require_programs(*names: str) -> None:
    """Raise one clear error if a needed program is not installed."""
    missing = [name for name in names if shutil.which(name) is None]
    if missing:
        raise RuntimeError(f"Required program not found: {', '.join(missing)}")


def run_command(command: Sequence[str], root: Path) -> int:
    """Run one command in the project root and return its exit code.

    In a dry run, only print the command and report success.
    """
    if _PREVIEW.get():
        print_planned(command)
        return 0

    print_step(command)

    # WHY: Windows starts npx.cmd only when given its full file name.
    program, *arguments = command
    program = shutil.which(program) or program

    # WHY: Commands are fixed lists, never text interpreted by a shell.
    return subprocess.run(
        [program, *arguments], cwd=root, env=_project_environment(), check=False
    ).returncode


def read_command(command: Sequence[str], root: Path) -> str | None:
    """Return the output of a quiet command, or None if it fails.

    Runs in a dry run too, so use it there only for commands that change nothing.
    """
    try:
        result = subprocess.run(
            command,
            cwd=root,
            env=_project_environment(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def _project_environment() -> dict[str, str]:
    """Return the environment variables for the project's own commands."""
    # WHY: uv warns when the environment running pup-sit
    #      is not the environment of the project.
    return {name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"}


def run_required(command: Sequence[str], root: Path) -> None:
    """Run a command that must succeed."""
    code = run_command(command, root)
    if code != 0:
        raise StepError(command, code)


def report_only(command: Sequence[str], root: Path, *, note: str) -> None:
    """Run a command whose failure is reported without stopping."""
    try:
        code = run_command(command, root)
    except OSError as exc:
        # WHY: A helpful extra must never end the run, even if it cannot start.
        print_note(f"{exc}. {note}")
        return
    if code != 0:
        print_note(note)
