<!--
SPDX-FileCopyrightText: 2024 Roy Wright

SPDX-License-Identifier: MIT
-->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

### Changed

### Fixed

## [0.3.5] - 2026-12-05

### Added

- `floorplan` tasks (`create`, `update`, `serve`, `stop`) for the floorplan
  Claude Code plugin's codebase map. They run only where the plugin is
  installed, and stop with a message elsewhere.

## [0.3.4] - 2026-12-05

### Changed

- `task release` leaves out the empty Added, Changed or Fixed headings when
  it moves the Unreleased entries into the new version's section, so they no
  longer appear in the changelog or the GitHub release notes. The empty
  headings in the 0.3.1, 0.3.2 and 0.3.3 sections, and in those releases'
  GitHub release notes, are removed.

## [0.3.3] - 2026-12-05

### Changed

- The PyPI project links are Homepage, Documentation, Changelog and Issues,
  replacing three links that all pointed to the GitHub repository.

## [0.3.2] - 2026-12-05

### Added

- The docs are published to GitHub Pages at
  <https://royw.github.io/version_bumper/> after CI passes on `main`, and
  the project's documentation URL points there.
- The docs site has a Reports section with the generated Metrics and Tests
  pages. `scripts/dev-metrics.py --markdown FILE` writes the metrics report as
  markdown, and `task docs:generate` uses it for
  `docs/generated/metrics.md`. The Tests page was already generated but not
  linked.
- CI builds the docs (`task docs:build`, zensical `--strict`), failing on
  any warning such as a broken link.
- README coverage badge showing the coverage measured by CI on `main`.
- CI workflow for pushes to `main` and pull requests: the pre-commit hooks,
  the complexity limit, and the tests under every supported Python with the
  coverage floor. The release workflow runs it on the tagged commit before
  publishing.

### Fixed

- `task docs:build` only worked in a shell with the project's virtual
  environment activated: its metrics step ran `pytest`, `radon` and `pylint`
  from the PATH. The docs scripts now run through `uv run`.
- Every `task` command failed in a fresh clone ("Path not found:
  .python-version"): the Taskfile read the git-ignored `.python-version` for
  a variable nothing used. The variable is removed.
- `task release:tag` read the default branch from `origin/HEAD`, which is not
  set in every clone: it printed "fatal: ref refs/remotes/origin/HEAD is not
  a symbolic ref" and ran `git push origin` with no branch. It now asks
  origin for its default branch, and stops if it cannot get it or if the
  current branch is not the default branch (the tag goes on the current
  commit).
- Upgraded `filelock` 4.2.10 → 4.3.3 in `uv.lock` for 30 advisories fixed
  in 4.3.0 and later. It is only used by the development tools (tox,
  virtualenv, pre-commit), not by the published package.

## [0.3.1] - 2026-12-05

### Added

- Release workflow: pushing a `vX.Y.Z` tag (`task release:tag`) tests it
  under every supported Python, builds, publishes to PyPI and creates the
  GitHub release. It can also be run by hand for an existing tag.

### Fixed

- Tests failed when a test of `main()` ran earlier in the same pytest worker:
  `main()` left a log handler on that test's closed output stream. Each test
  now removes the log handlers it added.

## [0.3.0] - 2026-12-05

### Added

- `bump` accepts several parts, applied in order: `bump minor a` takes
  1.0b2 to 1.1a1, and `bump patch dev` takes 1.0 to 1.0.1.dev1.
- `py.typed` marker (PEP 561) and the `Typing :: Typed` classifier, so type
  checkers use version_bumper's type hints instead of treating it as untyped.

### Changed

- **Breaking:** `bump` refuses a bump that would lower the version, such as
  `bump a` on 1.0b2 (→ 1.0a1) or `bump rc` on 1.0 (→ 1.0rc1), and leaves
  the file unchanged. The error suggests a release part to bump as well, or
  `version X` to set a version exactly. A bump that changes only the local
  label (`+...`) is still allowed.
- Python 3.13 and 3.14 are tested (`.python-versions`, tox) and listed in
  the classifiers.
- `task check` runs the tests with coverage and fails below 100% line and
  branch coverage (`fail_under` in `pyproject.toml`; abstract methods are
  excluded). Tests no longer read or write the real
  `~/.config/version_bumper.toml`.
- Tests restructured: CLI, version, command, and config-file tests are
  parametrized (each case reports separately), use pytest's `tmp_path`
  instead of writing under `tests/tmp/`, and the command tests remove the
  loguru handler they add. Weak assertions (partial JSON key matching,
  length-only checks, missing assertions) now check exact results.
- Split `get_command`, `Version.set` and `Version` part clearing, and the
  `--version` lookup into smaller helpers so every function in `src/` has a
  cyclomatic and cognitive complexity of at most 5. No behavior change.
- Complexity limit of 5 is now enforced for all project Python code:
  `metrics:complexity` fails on any function above 5 (radon cyclomatic for
  `src/`, `scripts/`, and `taskfiles/helpers/`; complexipy cognitive for those
  plus `tests/`, no longer excluding `clibones/`), and ruff's `C901` uses
  `max-complexity = 5`. The dev scripts and Taskfile helpers were refactored
  to meet it, with no behavior change.
- Removed the unused `sphinx` optional dependencies (furo, myst-parser,
  sphinx, sphinx-autodoc-typehints, sphinx-copybutton) and the matching
  Poetry group; documentation is built solely with Zensical.
- Removed Poetry from the development setup: the `[tool.poetry]` tables in
  `pyproject.toml`, the `check-pyproject` task, pre-commit hook and dev
  dependency, the `poetry` option in `scripts/swap_build_system.py`, and
  `poetry.lock.license`. `version_bumper` itself still reads and updates
  `tool.poetry.version` in other projects.

### Fixed

- `task test:all` only worked for the Python version already in `.venv`: for
  the others it recreated `.venv` without the test dependencies and failed.
  It now runs each version in an isolated environment.
- `scripts/run-mypy-all-python-versions.sh` read `.python-version` (one
  version) instead of `.python-versions`, and passed whenever the last
  version passed; it now checks every version and fails if any fails.
- A config file that cannot be parsed (`--config FILE`, or the default
  `~/.config/version_bumper.toml`, which is read on every run) crashed with a
  traceback. It is now a usage error (exit 2) naming the file.
- A config file's `pyproject_toml_path` (for example one written by
  `--save-config-as`) was ignored: the `--pyproject` default of each command
  overrode it, so `./pyproject.toml` was used instead.
- A `pyproject.toml` that cannot be read or written (for example in a
  read-only directory) is reported as an error naming the file instead of a
  `PermissionError` traceback.
- `scripts/dev-metrics.py` test-type filtering: the test file and test SLOC
  counts searched the whole tests directory instead of the selected test type
  subdirectories (so non-type directories such as `tests/helpers/` were
  counted), and a tests path that is itself a test type directory (for example
  `--tests tests/unit --test-type unit`) was dropped, so its tests were not
  counted, files directly under `tests/` were counted as its unit tests, and
  coverage ran the whole test suite.
- Writing `pyproject.toml` no longer changes its permissions to `0600`, and a
  symlinked `pyproject.toml` now has its target updated instead of the link
  being replaced by a regular file.
- `bump local` increments multi-digit trailing numbers correctly and keeps zero
  padding (`foo19` → `foo20`, not `foo110`).
- `get` exits with an error when none of the requested versions exist, instead
  of printing nothing and exiting 0.
- `--json`/`--text` help said they controlled input; they select the output
  format. `--longhelp` now describes the commands instead of template text.
- `set` on an integer part (epoch, major, minor, patch) with a missing or
  non-integer value reports a clear error instead of `invalid literal for int()`, and negative values are rejected.
- The development-checkout fallback version is PEP 440 normal form
  (`0.2.1.dev0` instead of `0.2.1dev`).
- A malformed `pyproject.toml` (for example a non-table `project` or a
  non-string `version`) is reported as an error instead of a traceback.
- Security: raised the `setuptools` dev dependency to `>=83.0.0,<85.0.0`
  (GHSA-xmj3-9gf7-h52w, CVE-2026-59890) and dropped `soupsieve`
  (CVE-2026-126190, CVE-2026-126191, CVE-2026-126193), which was only
  pulled in by the Sphinx `furo` theme.

## [0.2.1] - 2026-11-15

### Changed

- `uv.lock` is now tracked in version control; `task version:bump` commits it
  alongside `pyproject.toml`.
- `task env:check` uses `uv tool run` for pymarkdownlnt instead of relying on
  a global tool install.

### Fixed

- `task release:prepare` runs pre-commit hooks before the clean-tree gate so
  hook rewrites cannot land mid-pipeline, and warns when uncommitted changes
  remain (the project is not ready for `task release:tag`).

## [0.2.0] - 2026-11-15

### Added

- PEP 440-correct `Version` ordering via `packaging.version.Version` with a
  release-width tiebreaker; `Version` is now hashable, type-safe in
  comparisons, and preserves release segments beyond patch.
- Tests for PEP 440 ordering, hashing, extra release segments, config
  save/load paths, missing tables/files, and clibones coverage (now at 98%).

### Changed

- `version` command outputs the normalized version string.
- `get` warns on missing keys instead of printing `None`; `--all` is wired up.
- Dependency pins widened and development tools upgraded (pytest 9.2,
  ruff 0.17.5, mypy 2.4.1, sphinx 9.0.4, twine 7.0.0).
- Taskfiles reorganized into namespaced taskfiles
  (`docs`, `env`, `format`, `git`, `lint`, `metrics`, `release`, `test`,
  `version`) with cross-platform Python helpers.
- Documentation build migrated from MkDocs to Zensical
  (`zensical.toml`, `api-autonav` + `mkdocstrings` for the code reference).
- `DEV-README.md` and `README.md` refreshed for the uv-only workflow:
  removed obsolete MkDocs/`switch-to-*` backend switching docs and updated
  task examples to the namespaced taskfile commands.
- Refactored `Version.bump`/`set`/`__str__`, `PyProject.load_version`/
  `save_version`, `Settings.validate_arguments`, `LoggerControl.setup`, and
  `ConfigFile.parser`/`save_config_file` to extract helpers so all functions
  rate radon grade A (cyclomatic complexity < 6).

### Fixed

- `--save-config`/`--save-config-as` no longer crash on `Path` values.
- `PyProject.save_version` writes the dotted key's leaf and cleans up temp
  files on failure.
- `InfoControl` version fallback uses `__version__`; development fallback
  prefers `project.version`.
