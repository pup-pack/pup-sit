"""Get a project situated for push or release."""

from pathlib import Path
import sys

from pup_core.inspect.detect import resolve_repository_root
from pup_core.inspect.pyproject import load_pyproject

from pup_sit.base.errors import StepError
from pup_sit.run_steps import (
    report_only,
    require_programs,
    run_command,
    run_required,
)
from pup_sit.write_terminal import print_done, print_skipped

__all__ = ["run"]

# OBS: pytest exit code 5 means no tests were collected.
_PYTEST_NO_TESTS = 5


def run(*, root: Path | None = None) -> int:
    """Install, update, and check a Python project.

    Updates dependency and hook versions, then stages changes with git add.
    Nothing is committed or pushed.

    Args:
        root: Project root. If None, detect the current repository root.

    Returns:
        Process exit code. Zero means every required step succeeded.
        Otherwise, the exit code of the first required step that failed.
    """
    project_root = resolve_repository_root(root)

    # WHY: Stop before changing anything if this is not a Python project.
    load_pyproject(project_root)
    require_programs("uv", "uvx", "git")

    try:
        _update_environment(project_root)
        _run_git_hooks(project_root)

        # WHY: Projects without src/ have no Python source to type check or test.
        if (project_root / "src").is_dir():
            run_required(("uv", "run", "ty", "check"), project_root)
            _run_tests(project_root)
        else:
            print_skipped("Type checks and tests need a src/ folder.")

        _build_docs(project_root)
    except StepError as exc:
        print(f"\n[pup-sit] {exc}", file=sys.stderr)
        return exc.code

    print_done()
    return 0


def _update_environment(root: Path) -> None:
    """Install Python, then update and sync dependencies."""
    run_required(("uv", "python", "install"), root)
    run_required(("uv", "lock", "--upgrade"), root)
    run_required(("uv", "sync"), root)

    # WHY: Only report, because a fix may not be available yet.
    report_only(
        ("uv", "audit"),
        root,
        note=(
            "uv audit reported a dependency issue (see above). Continuing; "
            "update dependencies when a fix is available."
        ),
    )


def _run_git_hooks(root: Path) -> None:
    """Update Git hooks and run them on all files."""
    stage = ("git", "add", ".")
    hooks = ("uvx", "prek", "run", "--all-files")

    run_required(("uvx", "prek", "install", "--force"), root)
    run_required(("uvx", "prek", "update"), root)

    # WHY: The first pass may correct files, so only the second must succeed.
    run_required(stage, root)
    run_command(hooks, root)
    run_required(stage, root)
    run_required(hooks, root)


def _run_tests(root: Path) -> None:
    """Run tests when the project has any."""
    tests = root / "tests"
    if not any(
        path.is_file()
        for pattern in ("test_*.py", "*_test.py")
        for path in tests.rglob(pattern)
    ):
        print_skipped(
            "To run tests, add a tests/ folder to the project root with at least "
            "one test file, such as tests/test_example.py."
        )
        return

    command = ("uv", "run", "python", "-m", "pytest")
    code = run_command(command, root)

    if code == _PYTEST_NO_TESTS:
        print_skipped(
            "pytest found no tests. Add at least one function named test_... "
            "to a file in tests/."
        )
    elif code != 0:
        raise StepError(command, code)


def _build_docs(root: Path) -> None:
    """Build the documentation when it is configured."""
    if (root / "zensical.toml").is_file():
        run_required(("uv", "run", "python", "-m", "zensical", "build"), root)
    else:
        print_skipped("To build docs, add zensical.toml to the project root folder.")
