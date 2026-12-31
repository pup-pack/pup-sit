# pup-sit

<img
src="./images/pup.png"
alt="pup logo"
width="110">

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

## See Also

- [API](./api.md)
- [Contributing](https://github.com/pup-pack/pup-sit/blob/main/CONTRIBUTING.md)

## PUP Pack

This command-line tool is part of the
[Professional Upkeep of Projects (PUP) tools](https://github.com/pup-pack).
