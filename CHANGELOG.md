# Changelog

<!-- markdownlint-disable MD013 (long line) -->
<!-- markdownlint-disable MD024 (repeated sections) -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)**
and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

---

## [0.4.0] - 2027-01-02

### Changed

- **Breaking:** `pup-sit` is now a dry run that lists its commands.
  Use `--write` to run them and change files.
- `pup-sit --write` stops before changing anything if the project has uncommitted changes,
  including new files. It lists them and shows how to commit or stash.
- README.md and docs/index.md say that `pup-sit` is only for projects
  built on the PUP Pack templates, and why.
- Release procedure commits changes, then previews and runs `pup-sit`.

---

## [0.3.0] - 2026-12-31

### Added

- When a project lacks a tool that a step needs, such as `ty`, `pytest`, or
  `zensical`, `pup-sit` stops early and shows what `pyproject.toml` should include.

### Changed

- Streamlined CHANGELOG.md.

### Removed

- `sit.ps1` and `sit.sh`, which `pup-sit` replaces.

---

## [0.2.0] - 2026-12-31

### Added

- Release checks that were separate commands: `pup-clean`, `gha-tools`,
  `markdownlint-cli2`, `validate-pyproject`, `cffconvert`, `pup-check`,
  `zizmor`, `radon`, and the package build with `twine`.
- Updates for `uv` and Git, which never stop the run.
- A clear reason for each skipped step.

### Changed

- Type checks and tests run only when `src/` has a Python package.
- A failed Git hook version update is reported and does not stop the run.

---

## [0.1.0] - 2026-12-31

### Added

- Initial release of `pup-sit`.
- Added one command for Windows, macOS, and Linux that runs the steps
  in `sit.ps1` and `sit.sh`.
- Added detection of projects without `src/`, which skip type checks and tests.

---

## Notes on Versioning and Releases

- We use **SemVer**:
  - **MAJOR** - breaking changes
  - **MINOR** - backward-compatible additions
  - **PATCH** - fixes, documentation, tooling
- Versions are driven by git tags.
- Tag `vX.Y.Z` to release.
- Docs are deployed per version tag and aliased to **latest**.

## Release Procedure

Follow these steps when creating a new release.

### Task 1. Update release metadata

1. Update `CITATION.cff`: change `version` and `date-released`
2. Update `CHANGELOG.md`: move from unreleased, add entry, update links
3. Update `pyproject.toml`: update `[tool.hatch.version] fallback-version`

### Task 2. Set Up & Validate

NOTE: These commands will update key project support
files to those maintained by the PUP pack projects
and get the project situated for pushing or releasing.
Informational and suppressed security findings are fine.
To run steps one at a time,
see [CONTRIBUTING.md](./CONTRIBUTING.md).

```shell
# Optional - helps with frequent uvx calls.
$env:GITHUB_TOKEN = gh auth token

# Update supporting files.
uvx pup-up@latest --write

# Commit first. pup-sit stops if there are uncommitted changes.
git add .
git commit -m "Update shared files"

# Preview the commands, then get project situated for pushing.
uvx pup-sit@latest
uvx pup-sit@latest --write

# Test the CUSTOM built package.
uvx --from (Get-Item dist/*.whl).FullName pup-sit --version
```

If `pup-sit` stops, fix the problem it shows, commit, and run it again.
Optional: Check the docs (CTRL+C to quit).

```shell
uv run python -m zensical serve
```

### Task 3. Commit, push, tag

```shell
git add .
git commit -m "Prepare X.Y.Z"
git push -u origin main
```

Verify actions run on GitHub. After success
the following commands are the equivalent of:

```shell
# git tag vX.Y.Z -m "X.Y.Z"
# git push origin vX.Y.Z
```

```shell
uvx pup-check@latest
if ($LASTEXITCODE -ne 0) { throw "Repository validation failed" }

$version = uv run --no-sync python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['tool']['hatch']['version']['fallback-version'])"
if ($LASTEXITCODE -ne 0 -or -not $version) { throw "Cannot read project version" }

$tag = "v$version"

git tag -a $tag -m $version
if ($LASTEXITCODE -ne 0) { throw "Tag creation failed" }

git push origin $tag
```

### Task 4. Verify Publication

Verify that the GitHub Release and PyPI publication succeeded.
Confirm that PyPI serves the new version.

```shell
uvx pup-sit@latest --version
```

## Delete an Incorrect Tag (Only As Needed)

Use only to correct an erroneous tag, not to retry a failed workflow.
Do not reuse versions already published to PyPI or archived by Zenodo.
Do not delete a tag after its version is on PyPI.
Release a new version instead.

```shell
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z
```

## Links

[Unreleased]: https://github.com/pup-pack/pup-sit/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/pup-pack/pup-sit/releases/tag/v0.4.0
[0.3.0]: https://github.com/pup-pack/pup-sit/releases/tag/v0.3.0
[0.2.0]: https://github.com/pup-pack/pup-sit/releases/tag/v0.2.0
[0.1.0]: https://github.com/pup-pack/pup-sit/releases/tag/v0.1.0

<!-- markdownlint-enable MD013 (long line) -->
<!-- markdownlint-enable MD024 (repeated sections) -->
