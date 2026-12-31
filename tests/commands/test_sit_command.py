"""Tests for the sit command."""

from collections.abc import Callable, Sequence
from pathlib import Path
import subprocess
import sys

from pup_core.base.errors import PyprojectError
import pytest

from pup_sit import run_steps
from pup_sit.commands import sit

HOOKS = "uvx prek run --all-files"
TESTS = "uv run python -m pytest"
SETUP = [
    "uv python install",
    "uv lock --upgrade",
    "uv sync",
    "uv audit",
    "uvx prek install --force",
    "uvx prek update",
    "git add .",
    HOOKS,
    "git add .",
    HOOKS,
]
DOCS = "uv run python -m zensical build"

type Recorder = Callable[..., list[str]]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Create a project with source, a test, and docs."""
    (tmp_path / ".git").mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "tests" / "unit" / "test_example.py").touch()
    (tmp_path / "pyproject.toml").touch()
    (tmp_path / "zensical.toml").touch()
    return tmp_path


@pytest.fixture
def record(monkeypatch: pytest.MonkeyPatch, project: Path) -> Recorder:
    """Record commands instead of running them, with chosen exit codes."""

    def start(**codes: Sequence[int]) -> list[str]:
        remaining = {
            {"hooks": HOOKS, "tests": TESTS}.get(name, name.replace("_", " ")): list(
                values
            )
            for name, values in codes.items()
        }
        seen: list[str] = []

        def run(command: Sequence[str], root: Path) -> int:
            assert root == project.resolve()
            text = " ".join(command)
            seen.append(text)
            return remaining[text].pop(0) if remaining.get(text) else 0

        monkeypatch.setattr("pup_sit.run_steps.run_command", run)
        monkeypatch.setattr("pup_sit.commands.sit.run_command", run)
        monkeypatch.setattr("pup_sit.commands.sit.require_programs", lambda *_: None)
        return seen

    return start


def test_all_steps_run_in_order(project: Path, record: Recorder) -> None:
    """A source project runs the same steps as sit.ps1 and sit.sh."""
    seen = record()

    assert sit.run(root=project) == 0
    assert seen == [*SETUP, "uv run ty check", TESTS, DOCS]


def test_project_without_src_skips_type_checks_and_tests(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """A project without src/ updates, runs hooks, and builds docs."""
    (project / "src").rmdir()
    seen = record()

    assert sit.run(root=project) == 0
    assert seen == [*SETUP, DOCS]
    assert "SKIPPED: Type checks and tests need a src/ folder." in (
        capsys.readouterr().out
    )


def test_audit_and_first_hook_pass_do_not_stop(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """Audit findings and corrected files are not failures."""
    seen = record(uv_audit=[1], hooks=[1, 0])

    assert sit.run(root=project) == 0
    assert seen[-1] == DOCS
    assert "NOTE: uv audit reported a dependency issue" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("codes", "code", "last"),
    [
        ({"uv_lock_--upgrade": [2]}, 2, "uv lock --upgrade"),
        ({"hooks": [1, 1]}, 1, HOOKS),
        ({"uv_run_ty_check": [1]}, 1, "uv run ty check"),
        ({"tests": [3]}, 3, TESTS),
    ],
)
def test_required_failure_stops_with_its_exit_code(
    project: Path,
    record: Recorder,
    capsys: pytest.CaptureFixture[str],
    codes: dict[str, list[int]],
    code: int,
    last: str,
) -> None:
    """The first required failure ends the run."""
    seen = record(**codes)

    assert sit.run(root=project) == code
    assert seen[-1] == last
    captured = capsys.readouterr()
    assert f"FAILED (exit {code}): {last}" in captured.err
    assert "Done." not in captured.out


def test_missing_tests_and_docs_are_skipped(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """Projects without tests or docs still succeed."""
    (project / "tests" / "unit" / "test_example.py").unlink()
    (project / "zensical.toml").unlink()
    seen = record()

    assert sit.run(root=project) == 0
    assert seen == [*SETUP, "uv run ty check"]
    output = capsys.readouterr().out
    assert "SKIPPED: To run tests" in output
    assert "SKIPPED: To build docs" in output


def test_no_collected_tests_is_skipped(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pytest exit code 5 is a note, not a failure."""
    seen = record(tests=[5])

    assert sit.run(root=project) == 0
    assert seen[-1] == DOCS
    assert "SKIPPED: pytest found no tests." in capsys.readouterr().out


def test_nothing_runs_without_pyproject(project: Path, record: Recorder) -> None:
    """A folder that is not a Python project is left unchanged."""
    (project / "pyproject.toml").unlink()
    seen = record()

    with pytest.raises(PyprojectError):
        sit.run(root=project)
    assert seen == []


def test_missing_program_is_named() -> None:
    """A missing program is reported by name."""
    with pytest.raises(RuntimeError, match="no-such-program"):
        run_steps.require_programs("no-such-program")


def test_run_command_uses_root_and_clean_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Commands run in the project root without another environment active."""
    monkeypatch.setenv("VIRTUAL_ENV", "elsewhere")
    script = (
        "import os, pathlib, sys; pathlib.Path('here').touch(); "
        "sys.exit(9 if 'VIRTUAL_ENV' in os.environ else 7)"
    )

    assert run_steps.run_command((sys.executable, "-c", script), tmp_path) == 7
    assert (tmp_path / "here").is_file()


def test_module_reports_missing_pyproject_in_one_line(tmp_path: Path) -> None:
    """The command line gives a clear error for a folder with no project."""
    (tmp_path / ".git").mkdir()
    result = subprocess.run(
        [sys.executable, "-m", "pup_sit", "--root", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert result.stderr.startswith("[pup-sit] ERROR: pyproject.toml not found")
    assert "Traceback" not in result.stderr
