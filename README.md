# pup-sit: Professional Python Project: Get Situated

[![PyPI](https://img.shields.io/pypi/v/pup-sit?logo=pypi&label=pypi)](https://pypi.org/project/pup-sit/)
[![Docs Site](https://img.shields.io/badge/docs-site-blue?logo=github)](https://pup-pack.github.io/pup-sit/)
[![Repo](https://img.shields.io/badge/repo-GitHub-black?logo=github)](https://github.com/pup-pack/pup-sit)
[![Python 3.15](https://img.shields.io/badge/python-3.15%2B-blue?logo=python)](https://github.com/pup-pack/pup-sit/blob/main/pyproject.toml)
[![uv managed](https://img.shields.io/badge/uv-managed-DE5FE9)](https://docs.astral.sh/uv/)
[![ty type checked](https://img.shields.io/badge/ty-type_checked-2F80ED)](https://docs.astral.sh/ty/)
[![Zensical docs](https://img.shields.io/badge/Zensical-docs-purple)](https://zensical.org/)
[![MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](https://github.com/pup-pack/pup-sit/blob/main/LICENSE)

[![CI](https://github.com/pup-pack/pup-sit/actions/workflows/ci-python-zensical.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-sit/actions/workflows/ci-python-zensical.yml)
[![Docs-Deploy](https://github.com/pup-pack/pup-sit/actions/workflows/deploy-zensical.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-sit/actions/workflows/deploy-zensical.yml)
[![Pre-Release](https://github.com/pup-pack/pup-sit/actions/workflows/pre-release.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-sit/actions/workflows/pre-release.yml)
[![Release](https://github.com/pup-pack/pup-sit/actions/workflows/release-pypi.yml/badge.svg)](https://github.com/pup-pack/pup-sit/actions/workflows/release-pypi.yml)
[![Links](https://github.com/pup-pack/pup-sit/actions/workflows/links.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-sit/actions/workflows/links.yml)
[![Dependabot](https://img.shields.io/badge/Dependabot-enabled-brightgreen.svg)](https://github.com/pup-pack/pup-sit/security)

<!-- markdownlint-disable MD033 (html) -->

<img
src="https://raw.githubusercontent.com/pup-pack/pup-sit/main/docs/images/pup.png"
alt="pup logo"
width="110">

<!-- markdownlint-enable MD033 (html) -->

> Get a Python project ready to push or release with one command

Part of the PUP Pack (Professional Upkeep of Projects).

## Purpose

`pup-sit` gets a Python project situated for push or release.
It cleans up, updates dependencies, runs the checks and tests, and builds the docs,
skipping whatever your project doesn't have.

It stages changes with `git add`, but never commits or pushes.
If something important fails, it stops and shows you what to fix.

## Intended Use

`pup-sit` is only for projects built on the
[PUP Pack templates](https://github.com/pup-pack/templates).
It expects their layout, tools, and `.gitignore`.

Do not use it on other projects.
With `--write`, it does not ask before making changes, and it could:

- delete files that matter, such as source files kept in `build/` or `site/`
- upgrade dependencies that were held back on purpose
- replace existing Git hooks
- stage private files that `.gitignore` does not list

With `--write`, it stops if the project has uncommitted changes.

## Get Situated

Run from the project folder:

```shell
# preview: list the commands without running them
uvx pup-sit@latest

# run the commands and change files
uvx pup-sit@latest --write
```

The commands are the same on Windows, macOS, and Linux.

```shell
# situate a project in another folder
uvx pup-sit@latest --write --root C:\Repos\my-project

# show the version
uvx pup-sit@latest --version
```

Without `--write`, nothing is changed.

**Commit or stash your changes before using `--write`.**
If there are uncommitted changes, including new files, `pup-sit` stops
before changing anything, lists them, and shows what to do.

**With `--write`, this command changes files.** It deletes disposable files with `pup-clean`,
updates dependency, Git hook, and GitHub Actions versions,
lets the hooks correct files, and stages everything with `git add .`.
It never commits or pushes.
Review all changes before committing.

Using `pup-sit` is optional.
[CONTRIBUTING.md](https://github.com/pup-pack/pup-sit/blob/main/CONTRIBUTING.md)
shows how to run the steps one at a time.

## Steps

1. Delete disposable files with `pup-clean`.
2. Update and pin GitHub Actions with `gha-tools`.
3. Install the project's Python version.
4. Update and sync dependencies, then audit them.
5. Fix Markdown with `markdownlint-cli2`.
6. Install, update, and run the Git hooks with `prek`.
7. Check `pyproject.toml`, `CITATION.cff`, and the repository with `pup-check`.
8. Audit GitHub Actions with `zizmor`.
9. Check types with `ty`, report complexity with `radon`,
   and run tests with `pytest`.
10. Build the docs with `zensical`.
11. Build the package and check it with `twine`.
12. Update `uv` and Git, where that is safe.

Each command is printed before it runs.
In a preview, each command is printed but not run.
A step that does not apply is skipped, and the reason is printed.
All steps are safe to repeat.

## Results

The run stops at the first required step that fails
and returns that step's exit code.
A complete run returns exit code `0`.

Some results do not stop the run:

- `pup-clean`, `gha-tools`, `uv audit`, `markdownlint-cli2`, `zizmor`, `radon`,
  Git hook updates, and tool updates only report problems.
- The first pass of the Git hooks may correct files.
  Only the second pass must succeed.

Some steps run only where they apply:

- GitHub Actions updates need workflows and a `GITHUB_TOKEN`.
- Markdown fixes need Node.js and a `.markdownlint-cli2.yaml` file.
- Type checks, complexity, and tests need a Python package in `src/`
  (a folder with an `__init__.py` file).
- Tests need at least one test file in `tests/`.
- The docs build needs `zensical.toml`.
- The package build is only for projects published to PyPI.

On Windows, `uv` cannot be replaced while `uvx` is running,
so `pup-sit` checks for a new version and shows the command to run.
The Git for Windows updater runs only in a terminal, because it asks first.

## Requirements

- [uv](https://docs.astral.sh/uv/) and [Git](https://git-scm.com/)
- a Git repository with `pyproject.toml` and `prek.toml` in its root folder
- no uncommitted changes, when using `--write`
- `ty`, `pytest`, and `zensical` in the project's dependency groups,
  for the steps that use them

The project root is the nearest parent directory containing `.git`.
Nothing is changed if `pyproject.toml` is missing
or there are uncommitted changes.

`pup-sit` replaces the `sit.ps1` and `sit.sh` scripts.
Run it in one project at a time, because projects share uv's Python folder.

## Annotations

[.annotations/annotations.md](https://github.com/pup-pack/pup-sit/blob/main/.annotations/annotations.md)

## Changelog

[CHANGELOG.md](https://github.com/pup-pack/pup-sit/blob/main/CHANGELOG.md)

## Citation

[CITATION.cff](https://github.com/pup-pack/pup-sit/blob/main/CITATION.cff)

## Contributing

[CONTRIBUTING.md](https://github.com/pup-pack/pup-sit/blob/main/CONTRIBUTING.md)

## Documentation

[Documentation](https://pup-pack.github.io/pup-sit/)

## License

[MIT](https://github.com/pup-pack/pup-sit/blob/main/LICENSE)

## PUP Pack

This command-line tool is part of the
[Professional Upkeep of Projects (PUP) tools](https://github.com/pup-pack).
