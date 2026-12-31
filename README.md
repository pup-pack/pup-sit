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

> Get a project situated for push or release

Part of the PUP Pack (Professional Upkeep of Projects).

## Purpose

`pup-sit` gets a Python project situated for push or release.
It updates the project and runs its checks in one command.

## Get Situated

Run from the project folder:

```shell
uvx pup-sit@latest
```

The command is the same on Windows, macOS, and Linux.

```shell
# situate a project in another folder
uvx pup-sit@latest --root C:\Repos\my-project

# show the version
uvx pup-sit@latest --version
```

**This command changes files.** It updates dependency and Git hook versions,
lets the hooks correct files, and stages everything with `git add .`.
It never commits or pushes.
Review all changes before committing.

Using `pup-sit` is optional.
[CONTRIBUTING.md](https://github.com/pup-pack/pup-sit/blob/main/CONTRIBUTING.md)
shows how to run the steps one at a time.

## Steps

1. Install the project's Python version.
2. Update and sync dependencies, then audit them.
3. Install, update, and run the Git hooks with `prek`.
4. Check types with `ty`.
5. Run tests with `pytest`.
6. Build the docs with `zensical`.

Each command is printed before it runs.

## Results

The run stops at the first required step that fails
and returns that step's exit code.
A complete run returns exit code `0`.

Some results do not stop the run:

- `uv audit` only reports, because a fix may not be available yet.
- The first pass of the Git hooks may correct files.
  Only the second pass must succeed.
- Type checks and tests are skipped if there is no `src/` folder.
- Tests are skipped if there are none in `tests/`.
- The docs build is skipped if there is no `zensical.toml`.

## Requirements

- [uv](https://docs.astral.sh/uv/) and [Git](https://git-scm.com/)
- a Git repository with `pyproject.toml` in its root folder
- `ty`, `pytest`, and `zensical` in the project's dependency groups,
  for the steps that use them

The project root is the nearest parent directory containing `.git`.
Nothing is changed if `pyproject.toml` is missing.

`pup-sit` runs the same steps as `sit.ps1` and `sit.sh`.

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
