"""Run the external commands that situate a project."""

from collections.abc import Sequence
import os
from pathlib import Path
import shutil
import subprocess

from pup_sit.base.errors import StepError
from pup_sit.write_terminal import print_note, print_step

__all__ = ["report_only", "require_programs", "run_command", "run_required"]


def require_programs(*names: str) -> None:
    """Raise one clear error if a needed program is not installed."""
    missing = [name for name in names if shutil.which(name) is None]
    if missing:
        raise RuntimeError(f"Required program not found: {', '.join(missing)}")


def run_command(command: Sequence[str], root: Path) -> int:
    """Run one command in the project root and return its exit code."""
    print_step(command)

    # WHY: uv warns when the environment running pup-sit
    #      is not the environment of the project.
    environment = {
        name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"
    }

    # WHY: Windows starts npx.cmd only when given its full file name.
    program, *arguments = command
    program = shutil.which(program) or program

    # WHY: Commands are fixed lists, never text interpreted by a shell.
    return subprocess.run(
        [program, *arguments], cwd=root, env=environment, check=False
    ).returncode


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
