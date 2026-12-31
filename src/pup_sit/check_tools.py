"""Check that the tools a project needs are installed in its environment."""

from collections.abc import Mapping
from pathlib import Path
import re
from typing import Any

from pup_sit.base.errors import MissingToolsError
from pup_sit.run_steps import read_command

__all__ = ["require_tools"]

_LIST_INSTALLED = (
    "from importlib.metadata import distributions; "
    "print(*[item.name for item in distributions()])"
)

# REQ: Keep these the same as the standard pyproject.toml, without its comments.
_DEPENDENCY_GROUPS = """\
[dependency-groups]
dev = [
    "pytest",
    "pytest-cov",
    "ruff",
    "ty",
]

docs = [
    "zensical",
    "mkdocstrings[python]",
]
"""
_DEFAULT_GROUPS = """
[tool.uv]
default-groups = "all"
"""


def require_tools(
    root: Path, configuration: Mapping[str, Any], tools: Mapping[str, str]
) -> None:
    """Stop and show the pyproject.toml fix if a needed tool is missing.

    Args:
        root: Project root.
        configuration: Contents of pyproject.toml.
        tools: Needed tools, each with the dependency group it belongs to.

    Raises:
        MissingToolsError: If the project's environment lacks a needed tool.
    """
    if not tools:
        return

    output = read_command(("uv", "run", "python", "-c", _LIST_INSTALLED), root)
    # WHY: If the environment cannot be read, let the step itself report the problem.
    if output is None:
        return

    installed = {_normalize(name) for name in output.split()}
    missing = {name: group for name, group in tools.items() if name not in installed}
    if missing:
        raise MissingToolsError(list(missing), _describe_fix(configuration, missing))


def _describe_fix(configuration: Mapping[str, Any], missing: Mapping[str, str]) -> str:
    """Show the standard pyproject.toml sections that install the missing tools."""
    groups = configuration.get("dependency-groups", {})
    listed = {
        _normalize(entry)
        for entries in groups.values()
        for entry in entries
        if isinstance(entry, str)
    }

    # WHY: uv installs only the dev group unless default-groups names others.
    default = configuration.get("tool", {}).get("uv", {}).get("default-groups", ["dev"])
    needs_default = default != "all" and (
        any(name in listed for name in missing)
        or any(group not in default for group in missing.values())
    )

    if not needs_default and all(name in listed for name in missing):
        return "pyproject.toml lists these tools. Run uv sync and read its messages."

    sections = _DEPENDENCY_GROUPS + (_DEFAULT_GROUPS if needs_default else "")
    return (
        "pyproject.toml should include the following. It can list more.\n"
        "If a section is already there, update it instead of adding another.\n\n"
        f"{sections}"
    )


def _normalize(requirement: str) -> str:
    """Return the standard form of the package name that starts a requirement."""
    name = re.match(r"[\w.-]*", requirement.strip())
    return re.sub(r"[-_.]+", "-", name.group() if name else "").lower()
