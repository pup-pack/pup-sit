"""Get a project situated for push or release.

By default, only list the commands. With write, run them.
Every step is safe to repeat. A step that does not apply is skipped with
a reason. Helpful extras only report problems; required steps stop the run.
"""

import os
from pathlib import Path
import shutil
import sys
from typing import Any

from pup_core.inspect.detect import resolve_repository_root
from pup_core.inspect.pyproject import load_pyproject
from pup_core.templates.baseline import infer_layers

from pup_sit.base.errors import MissingToolsError, StepError
from pup_sit.check_tools import require_tools
from pup_sit.run_steps import (
    preview_commands,
    read_command,
    report_only,
    require_programs,
    run_command,
    run_required,
)
from pup_sit.write_terminal import (
    print_done,
    print_note,
    print_preview_done,
    print_preview_start,
    print_skipped,
)

__all__ = ["run"]

# OBS: pytest exit code 5 means no tests were collected.
_PYTEST_NO_TESTS = 5

_MAX_CHANGES_SHOWN = 10


def run(*, root: Path | None = None, write: bool = False) -> int:
    """List or run the steps that clean, update, and check a Python project.

    Without write, lists the commands and changes nothing.
    With write, stops before changing anything if there is uncommitted work.
    Updates dependency, Git hook, and GitHub Actions versions,
    then stages changes with git add.
    Nothing is committed or pushed.

    Args:
        root: Project root. If None, detect the current repository root.
        write: Whether to run the commands. False means dry run only.

    Returns:
        Process exit code. Zero means every required step succeeded.
        Otherwise, the exit code of the first required step that failed.
    """
    project_root = resolve_repository_root(root)

    # WHY: Stop before changing anything if this is not a Python project.
    configuration = load_pyproject(project_root)
    require_programs("uv", "uvx", "git")
    problem = _find_uncommitted_work(project_root)

    if not write:
        print_preview_start()
        with preview_commands():
            _run_steps(project_root, configuration, write=False)
            _update_tools(project_root)
        if problem:
            reason = problem.splitlines()[0].removeprefix("STOPPED: ")
            print_note(f"{reason} With --write, pup-sit will stop and show what to do.")
        print_preview_done()
        return 0

    if problem:
        raise RuntimeError(problem)

    try:
        _run_steps(project_root, configuration, write=True)
    except (MissingToolsError, StepError) as exc:
        print(
            f"\n[pup-sit] {exc}\n"
            "[pup-sit] Fix the problem shown above and commit your changes. "
            "Then run pup-sit again with --write.",
            file=sys.stderr,
        )
        return exc.code

    # WHY: Last, so that a tool update can never interrupt the project's own steps.
    _update_tools(project_root)

    print_done()
    return 0


def _run_steps(root: Path, configuration: dict[str, Any], *, write: bool) -> None:
    """Take every step for the project itself, in order."""
    # WHY: Steps that change files come before the hooks that stage them.
    _clean(root)
    _update_actions(root)
    _update_environment(root)
    # WHY: Looking for installed tools would create the environment.
    if write:
        _check_tools(root, configuration)
    _fix_markdown(root)
    _run_git_hooks(root)

    _check_metadata(root)
    _audit_actions(root)
    _check_source(root)
    _build_docs(root)
    _build_package(root, write=write)


def _find_uncommitted_work(root: Path) -> str | None:
    """Explain uncommitted changes, including new files, or return None."""
    # WHY: Later steps delete, update, and stage files.
    #      With everything committed, Git can undo what they do to tracked files.
    status = read_command(("git", "status", "--short"), root)
    if status is None:
        return (
            "STOPPED: Git could not check this project for uncommitted changes.\n"
            "pup-sit has not changed anything.\n"
            "Run git status in the project folder to see the problem."
        )

    changes = status.splitlines()
    if not changes:
        return None

    shown = changes[:_MAX_CHANGES_SHOWN]
    if len(changes) > len(shown):
        shown.append(f"... and {len(changes) - len(shown)} more")
    listed = "\n".join(f"  {line}" for line in shown)
    return (
        "STOPPED: This project has uncommitted changes.\n"
        "pup-sit has not changed anything.\n\n"
        f"{listed}\n\n"
        "Save your work first. Choose one:\n\n"
        "1. Commit your changes:\n"
        "  git add .\n"
        '  git commit -m "Describe changes"\n\n'
        "2. Or stash your changes to set them aside:\n"
        "  git stash --include-untracked\n"
        "  To bring them back later: git stash pop\n\n"
        "Then run pup-sit again with --write."
    )


def _clean(root: Path) -> None:
    """Delete disposable files, such as caches and old builds."""
    report_only(
        ("uvx", "pup-clean@latest", "--delete"),
        root,
        note=(
            "Some disposable files were not deleted. A program may be using them. "
            "Continuing."
        ),
    )


def _update_actions(root: Path) -> None:
    """Pin GitHub Actions to the exact commits of their newest releases."""
    targets = _action_files(root, ".github/workflows")
    if not targets:
        print_skipped("There are no GitHub Actions workflows to update.")
        return

    # WHY: Without a token, GitHub soon refuses the many version requests.
    if not os.environ.get("GITHUB_TOKEN"):
        print_skipped(
            "Updating GitHub Actions needs GITHUB_TOKEN. This is optional. "
            "Maintainers can set it for this terminal with GitHub CLI. "
            "PowerShell: $env:GITHUB_TOKEN = gh auth token  "
            'macOS or Linux: export GITHUB_TOKEN="$(gh auth token)"'
        )
        return

    report_only(
        (
            "uvx",
            "gha-tools@latest",
            "autoupdate",
            "--pin=all",
            "-s",
            "specific",
            "--write",
            *targets,
        ),
        root,
        note="GitHub Actions were not all updated. Continuing; try again later.",
    )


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


def _check_tools(root: Path, configuration: dict[str, Any]) -> None:
    """Check early for the tools that later steps need from the project."""
    tools: dict[str, str] = {}
    if _has_package(root):
        tools["ty"] = "dev"
        if _has_tests(root):
            tools["pytest"] = "dev"
            # WHY: pytest rejects the coverage options without this plugin.
            settings = root / ".pytest.toml"
            if not settings.is_file():
                settings = root / "pyproject.toml"
            if "--cov" in settings.read_text(encoding="utf-8"):
                tools["pytest-cov"] = "dev"
    if (root / "zensical.toml").is_file():
        tools["zensical"] = "docs"
    require_tools(root, configuration, tools)


def _has_package(root: Path) -> bool:
    """Tell whether src/ has a Python package to type check and test."""
    return any((root / "src").rglob("__init__.py"))


def _has_tests(root: Path) -> bool:
    """Tell whether tests/ has at least one test file."""
    return any(
        path.is_file()
        for pattern in ("test_*.py", "*_test.py")
        for path in (root / "tests").rglob(pattern)
    )


def _fix_markdown(root: Path) -> None:
    """Fix Markdown style where the project has settings for it."""
    if not (root / ".markdownlint-cli2.yaml").is_file():
        print_skipped("Markdown fixes need a .markdownlint-cli2.yaml file.")
    elif shutil.which("npx") is None:
        print_skipped("Markdown fixes need Node.js. This is optional.")
    else:
        # WHY: --yes lets npx get the tool without stopping to ask.
        report_only(
            ("npx", "--yes", "markdownlint-cli2", "--fix"),
            root,
            note="Some Markdown needs changes by hand (see above). Continuing.",
        )


def _run_git_hooks(root: Path) -> None:
    """Update Git hooks and run them on all files."""
    stage = ("git", "add", ".")
    hooks = ("uvx", "prek", "run", "--all-files")

    run_required(("uvx", "prek", "install", "--force"), root)
    report_only(
        ("uvx", "prek", "update"),
        root,
        note="Git hook versions were not all updated. Continuing with current ones.",
    )

    # WHY: The first pass may correct files, so only the second must succeed.
    run_required(stage, root)
    run_command(hooks, root)
    run_required(stage, root)
    run_required(hooks, root)


def _check_metadata(root: Path) -> None:
    """Check project metadata and that the repository agrees with itself."""
    run_required(
        ("uvx", "--with", "packaging", "validate-pyproject", "pyproject.toml"), root
    )
    if (root / "CITATION.cff").is_file():
        run_required(("uvx", "cffconvert", "--validate"), root)
    else:
        print_skipped("There is no CITATION.cff to check.")
    run_required(("uvx", "pup-check@latest"), root)


def _audit_actions(root: Path) -> None:
    """Report security findings in the GitHub configuration."""
    targets = _action_files(root, ".github")
    if not targets:
        print_skipped("There is no .github/ folder to audit.")
        return
    report_only(
        ("uvx", "zizmor@latest", *targets),
        root,
        note=(
            "zizmor reported findings or could not finish (see above). "
            "Informational findings are fine. Continuing."
        ),
    )


def _check_source(root: Path) -> None:
    """Check types and complexity and run tests when there is a Python package."""
    if not _has_package(root):
        print_skipped(
            "Type checks and tests need a Python package in src/ "
            "(a folder with an __init__.py file)."
        )
        return

    run_required(("uv", "run", "ty", "check"), root)
    # OBS: Lists only code graded C or worse. No list is good; C is acceptable.
    report_only(
        ("uvx", "radon", "cc", "src", "-s", "-a", "-n", "C"),
        root,
        note="The complexity report could not finish. Continuing.",
    )
    _run_tests(root)


def _run_tests(root: Path) -> None:
    """Run tests when the project has any."""
    if not _has_tests(root):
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


def _build_package(root: Path, *, write: bool) -> None:
    """Build and check the package of a project that is published to PyPI."""
    layers = infer_layers(
        repo_root=root,
        repo_name=root.name,
        files={path.name for path in root.iterdir()},
    )
    if "ALL-PY-SRC-PYPI" not in layers:
        print_skipped("The package build is only for projects published to PyPI.")
        return

    # WHY: --clear removes old builds, so only the new files are checked.
    run_required(("uv", "build", "--clear"), root)
    if not write:
        # WHY: The new files do not exist yet, so their names are not known.
        run_required(("uvx", "twine", "check", "dist/*"), root)
        return
    built = sorted(
        path.relative_to(root).as_posix()
        for pattern in ("*.whl", "*.tar.gz")
        for path in (root / "dist").glob(pattern)
    )
    run_required(("uvx", "twine", "check", *built), root)


def _update_tools(root: Path) -> None:
    """Update uv and Git where that is safe. Problems are only reported."""
    if sys.platform != "win32":
        report_only(
            ("uv", "self", "update"),
            root,
            note=(
                "uv was not updated. This is fine. If another tool installed uv, "
                "update it there, for example: brew upgrade uv"
            ),
        )
        return

    # WHY: Windows cannot replace uv while uvx is running this command,
    #      and an interrupted update can leave uv unusable. Only check here.
    report_only(
        ("uv", "self", "update", "--dry-run"),
        root,
        note="uv could not check for a new version. This is fine.",
    )
    print_skipped("If a new uv version is listed above, run: uv self update")

    # WHY: The Git updater asks before installing, so someone must be there to answer.
    # OBS: Check output too. On Windows, empty input (NUL) also reports a terminal.
    if all(stream and stream.isatty() for stream in (sys.stdin, sys.stdout)):
        report_only(
            ("git", "update-git-for-windows"),
            root,
            note="Git was not updated, or its installer is now open. This is fine.",
        )
    else:
        print_skipped("To update Git for Windows, run: git update-git-for-windows")


def _action_files(root: Path, folder: str) -> list[str]:
    """List the places in this repository that hold GitHub configuration."""
    # OBS: A repository that publishes a GitHub Action keeps it in the root folder.
    found = [name for name in ("action.yml", "action.yaml") if (root / name).is_file()]
    if (root / folder).is_dir():
        found.append(folder)
    return found
