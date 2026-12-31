"""Tests for the check of the tools a project needs."""

from pathlib import Path
from typing import Any

import pytest

from pup_sit.base.errors import MissingToolsError
from pup_sit.check_tools import require_tools

TOOLS = {"ty": "dev", "zensical": "docs"}
GROUPS = {"dev": ["ty>=0.1"], "docs": ["Zensical", {"include-group": "dev"}]}
BLOCK = 'dev = [\n    "pytest",\n    "pytest-cov",\n    "ruff",\n    "ty",\n]'
DEFAULT = '[tool.uv]\ndefault-groups = "all"'


@pytest.mark.parametrize(
    ("installed", "configuration", "expected", "unexpected"),
    [
        # Listed in a group that uv does not install by default.
        ("ty", {"dependency-groups": GROUPS}, [BLOCK, DEFAULT], ["installed: ty"]),
        # Not listed in a group that uv installs by default.
        ("zensical", {}, ["installed: ty\n", BLOCK], [DEFAULT]),
        # Not listed, and every group is installed.
        (
            "",
            {"tool": {"uv": {"default-groups": "all"}}},
            ["installed: ty, zensical", BLOCK],
            [DEFAULT],
        ),
        # Listed and selected, but still not installed.
        (
            "ty",
            {"dependency-groups": GROUPS, "tool": {"uv": {"default-groups": "all"}}},
            ["Run uv sync"],
            [BLOCK, DEFAULT],
        ),
    ],
)
def test_missing_tools_show_the_standard_sections(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    installed: str,
    configuration: dict[str, Any],
    expected: list[str],
    unexpected: list[str],
) -> None:
    """The message shows only the sections that this project needs."""
    monkeypatch.setattr("pup_sit.check_tools.read_command", lambda *_: installed)

    with pytest.raises(MissingToolsError) as caught:
        require_tools(tmp_path, configuration, TOOLS)

    message = str(caught.value)
    assert all(text in message for text in expected)
    assert not any(text in message for text in unexpected)


@pytest.mark.parametrize("output", ["ty Zensical other", None])
def test_installed_or_unknown_tools_do_not_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, output: str | None
) -> None:
    """Installed tools pass, and an unreadable environment is left to later steps."""
    monkeypatch.setattr("pup_sit.check_tools.read_command", lambda *_: output)

    require_tools(tmp_path, {}, TOOLS)
