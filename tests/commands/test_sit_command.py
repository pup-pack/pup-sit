"""Tests for the sit command."""

from collections.abc import Callable, Sequence
from pathlib import Path
import shutil
import subprocess
import sys

from pup_core.base.errors import PyprojectError
import pytest

from pup_sit import run_steps
from pup_sit.commands import sit

HOOKS = "uvx prek run --all-files"
TESTS = "uv run python -m pytest"
CLEAN = "uvx pup-clean@latest --delete"
ACTIONS = "uvx gha-tools@latest autoupdate --pin=all -s specific --write"
MARKDOWN = "npx --yes markdownlint-cli2 --fix"
SETUP = [
    CLEAN,
    f"{ACTIONS} .github/workflows",
    "uv python install",
    "uv lock --upgrade",
    "uv sync",
    "uv audit",
    MARKDOWN,
    "uvx prek install --force",
    "uvx prek update",
    "git add .",
    HOOKS,
    "git add .",
    HOOKS,
    "uvx --with packaging validate-pyproject pyproject.toml",
    "uvx cffconvert --validate",
    "uvx pup-check@latest",
    "uvx zizmor@latest .github",
]
SOURCE = ["uv run ty check", "uvx radon cc src -s -a -n C"]
TWINE = "uvx twine check dist/demo-1.0.0-py3-none-any.whl dist/demo-1.0.0.tar.gz"
UV_UPDATE = "uv self update"
GIT_UPDATE = "git update-git-for-windows"
PYPROJECT = """
[build-system]
requires = ["hatchling"]
[project]
name = "demo"
classifiers = ["Programming Language :: Python :: 3"]
urls.Homepage = "https://example.com"
[tool.hatch]
version.source = "vcs"
"""
DOCS = "uv run python -m zensical build"

type Recorder = Callable[..., list[str]]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Create a published project where every step applies."""
    (tmp_path / ".git").mkdir()
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / "src" / "demo").mkdir(parents=True)
    (tmp_path / "src" / "demo" / "__init__.py").touch()
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "demo-1.0.0-py3-none-any.whl").touch()
    (tmp_path / "dist" / "demo-1.0.0.tar.gz").touch()
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "tests" / "unit" / "test_example.py").touch()
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    for name in (
        "zensical.toml",
        "prek.toml",
        "CITATION.cff",
        ".markdownlint-cli2.yaml",
    ):
        (tmp_path / name).touch()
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
        monkeypatch.setattr(
            "pup_sit.check_tools.read_command",
            lambda *_: "ty pytest pytest-cov zensical",
        )
        monkeypatch.setattr("pup_sit.commands.sit.require_programs", lambda *_: None)
        monkeypatch.setattr("pup_sit.commands.sit.shutil.which", lambda name: name)
        monkeypatch.setattr("pup_sit.commands.sit.sys.platform", "linux")
        monkeypatch.setenv("GITHUB_TOKEN", "test")
        return seen

    return start


def test_all_steps_run_in_order(project: Path, record: Recorder) -> None:
    """A published project runs every step, with tool updates last."""
    seen = record()

    assert sit.run(root=project) == 0
    assert seen == [
        *SETUP,
        *SOURCE,
        TESTS,
        DOCS,
        "uv build --clear",
        TWINE,
        UV_UPDATE,
    ]


def test_project_without_src_skips_type_checks_and_tests(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """A project without src/ updates, runs hooks, and builds docs."""
    shutil.rmtree(project / "src")
    seen = record()

    assert sit.run(root=project) == 0
    assert seen == [*SETUP, DOCS, UV_UPDATE]
    output = capsys.readouterr().out
    assert "SKIPPED: Type checks and tests need a Python package in src/" in output
    assert "SKIPPED: The package build is only for projects published" in output


def test_src_without_a_package_skips_type_checks_and_tests(
    project: Path, record: Recorder
) -> None:
    """Scripts in src/ without an __init__.py file are not a package."""
    (project / "src" / "demo" / "__init__.py").rename(project / "src" / "app.py")
    seen = record()

    assert sit.run(root=project) == 0
    assert not {*SOURCE, TESTS} & set(seen)


def test_student_project_skips_what_it_does_not_have(
    project: Path,
    record: Recorder,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A small project with no token, metadata, or Node.js still succeeds."""
    shutil.rmtree(project / ".github")
    for name in ("CITATION.cff", ".markdownlint-cli2.yaml"):
        (project / name).unlink()
    (project / "pyproject.toml").write_text(
        '[project]\nname = "demo"\n', encoding="utf-8"
    )
    seen = record()
    monkeypatch.delenv("GITHUB_TOKEN")

    assert sit.run(root=project) == 0
    assert seen == [
        CLEAN,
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
        "uvx --with packaging validate-pyproject pyproject.toml",
        "uvx pup-check@latest",
        *SOURCE,
        TESTS,
        DOCS,
        UV_UPDATE,
    ]
    output = capsys.readouterr().out
    for reason in ("workflows to update", "CITATION.cff", ".github/"):
        assert reason in output


def test_actions_are_not_updated_without_a_token(
    project: Path,
    record: Recorder,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A missing token is explained and the audit still runs."""
    seen = record()
    monkeypatch.delenv("GITHUB_TOKEN")

    assert sit.run(root=project) == 0
    assert not any("gha-tools" in command for command in seen)
    assert "uvx zizmor@latest .github" in seen
    assert "needs GITHUB_TOKEN" in capsys.readouterr().out


def test_markdown_is_skipped_without_node(
    project: Path, record: Recorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Node.js is optional."""
    seen = record()
    monkeypatch.setattr("pup_sit.commands.sit.shutil.which", lambda _: None)

    assert sit.run(root=project) == 0
    assert MARKDOWN not in seen


def test_action_repository_includes_its_action_file(
    project: Path, record: Recorder
) -> None:
    """A repository that publishes an action has it updated and audited."""
    (project / "action.yml").touch()
    seen = record()

    assert sit.run(root=project) == 0
    assert f"{ACTIONS} action.yml .github/workflows" in seen
    assert "uvx zizmor@latest action.yml .github" in seen


@pytest.mark.parametrize(
    ("reads", "shows", "asks"),
    [(True, True, True), (True, False, False), (False, True, False)],
)
def test_windows_checks_uv_and_only_asks_about_git_when_someone_can_answer(
    project: Path,
    record: Recorder,
    monkeypatch: pytest.MonkeyPatch,
    reads: bool,
    shows: bool,
    asks: bool,
) -> None:
    """Windows never replaces uv while uvx is running."""
    seen = record()
    monkeypatch.setattr("pup_sit.commands.sit.sys.platform", "win32")
    monkeypatch.setattr("sys.stdin.isatty", lambda: reads, raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: shows, raising=False)

    assert sit.run(root=project) == 0
    assert UV_UPDATE not in seen
    assert "uv self update --dry-run" in seen
    assert (GIT_UPDATE in seen) is asks


@pytest.mark.parametrize(
    "extra",
    [
        CLEAN,
        f"{ACTIONS} .github/workflows",
        "uv audit",
        MARKDOWN,
        "uvx prek update",
        "uvx zizmor@latest .github",
        "uvx radon cc src -s -a -n C",
        UV_UPDATE,
    ],
)
def test_helpful_extras_never_stop_the_run(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str], extra: str
) -> None:
    """Every extra reports its problem and the run still succeeds."""
    seen = record(**{extra: [1]})

    assert sit.run(root=project) == 0
    assert seen[-1] == UV_UPDATE
    output = capsys.readouterr().out
    assert output.count("NOTE: ") == 1
    assert "Done." in output


def test_audit_and_first_hook_pass_do_not_stop(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """Audit findings and corrected files are not failures."""
    seen = record(uv_audit=[1], hooks=[1, 0])

    assert sit.run(root=project) == 0
    assert DOCS in seen
    assert "NOTE: uv audit reported a dependency issue" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("codes", "code", "last"),
    [
        ({"uv_lock_--upgrade": [2]}, 2, "uv lock --upgrade"),
        ({"hooks": [1, 1]}, 1, HOOKS),
        ({"uv_run_ty_check": [1]}, 1, "uv run ty check"),
        ({"tests": [3]}, 3, TESTS),
        ({"uvx_pup-check@latest": [1]}, 1, "uvx pup-check@latest"),
        ({"uvx_cffconvert_--validate": [1]}, 1, "uvx cffconvert --validate"),
        ({"uv_build_--clear": [2]}, 2, "uv build --clear"),
        ({TWINE: [1]}, 1, TWINE),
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
    assert "then run pup-sit again" in captured.err
    assert "Done." not in captured.out


def test_missing_tests_and_docs_are_skipped(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """Projects without tests or docs still succeed."""
    (project / "tests" / "unit" / "test_example.py").unlink()
    (project / "zensical.toml").unlink()
    seen = record()

    assert sit.run(root=project) == 0
    assert seen == [*SETUP, *SOURCE, "uv build --clear", TWINE, UV_UPDATE]
    output = capsys.readouterr().out
    assert "SKIPPED: To run tests" in output
    assert "SKIPPED: To build docs" in output


def test_no_collected_tests_is_skipped(
    project: Path, record: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    """Pytest exit code 5 is a note, not a failure."""
    seen = record(tests=[5])

    assert sit.run(root=project) == 0
    assert DOCS in seen
    assert "SKIPPED: pytest found no tests." in capsys.readouterr().out


def test_nothing_runs_without_pyproject(project: Path, record: Recorder) -> None:
    """A folder that is not a Python project is left unchanged."""
    (project / "pyproject.toml").unlink()
    seen = record()

    with pytest.raises(PyprojectError):
        sit.run(root=project)
    assert seen == []


def test_missing_tools_stop_early_and_show_the_fix(
    project: Path,
    record: Recorder,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Missing tools stop the run before the hooks change any files."""
    seen = record()
    monkeypatch.setattr("pup_sit.check_tools.read_command", lambda *_: "pytest")

    assert sit.run(root=project) == 1
    assert HOOKS not in seen
    error = capsys.readouterr().err
    assert "not installed: ty, zensical" in error
    assert "[dependency-groups]" in error
    assert 'default-groups = "all"' in error


def test_missing_program_is_named() -> None:
    """A missing program is reported by name."""
    with pytest.raises(RuntimeError, match="no-such-program"):
        run_steps.require_programs("no-such-program")


def test_extra_that_cannot_start_is_only_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A program that is not installed does not end the run."""
    run_steps.report_only(("no-such-program",), tmp_path, note="This is fine.")

    assert "NOTE: " in capsys.readouterr().out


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
