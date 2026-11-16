#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT
#

"""Task helper utilities used by go-task Taskfiles.

This module provides a small CLI that consolidates linting checks which are
awkward to express in YAML (or need to be cross-platform).

Subcommands:
- check-tmp-paths <path>
  - Searches Python files under <path> for hardcoded '"/tmp/' occurrences.
  - Exits non-zero when any matches are found.
- check-init-py <path>
  - Ensures __init__.py files under <path> contain only docstrings (no code).
  - Exits non-zero on violations.
- check-emojis <path>
  - Searches for emojis in files matching <path>.
  - Exits non-zero when any matches are found.
- fix-emojis <path>
  - Replaces emoji characters in files matching <path> using EMOJI_REPLACEMENTS_MAP.
- executable-exists <path>
  - Checks if the given executable name exists on PATH.
  - Exits zero when found, non-zero otherwise.

Environment:
- EMOJI_REPLACEMENTS_MAP
  - Space-separated "emoji:replacement" pairs.
"""

from __future__ import annotations

import argparse
import ast
import os
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path


def _has_glob_chars(value: str) -> bool:
    """Return True if the string contains glob metacharacters."""
    return any(ch in value for ch in "*?[")


def _iter_paths_from_spec(path_spec: str) -> Iterable[Path]:
    """Yield paths matching a path spec.

    The spec may be a literal path or a glob (e.g. 'src/**/*.py').
    """
    if _has_glob_chars(path_spec):
        yield from Path().glob(path_spec)
        return

    p = Path(path_spec)
    if p.exists():
        yield p


def _iter_files_from_spec(path_spec: str) -> Iterable[Path]:
    """Yield files matching `path_spec`.

    If the spec resolves to a directory, yields all files under it.
    """
    for p in _iter_paths_from_spec(path_spec):
        if p.is_file():
            yield p
            continue
        if p.is_dir():
            yield from (f for f in p.rglob("*") if f.is_file())


def _out(line: str) -> None:
    """Write a single line to stdout."""
    sys.stdout.write(line + "\n")


def _err(line: str) -> None:
    """Write a single line to stderr."""
    sys.stderr.write(line + "\n")


def _replace_emojis_in_file(path: Path, replacements: dict[str, str]) -> bool:
    """Replace emojis in a single file.

    Returns True if the file was modified.
    """
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return False

    updated = content
    for emoji, replacement in replacements.items():
        updated = updated.replace(emoji, replacement)

    if updated == content:
        return False

    path.write_text(updated, encoding="utf-8")
    return True


def _search_emojis_in_files(emojis: list[str], files: Iterable[Path]) -> bool:
    """Search for any of `emojis` in `files`.

    Prints matching lines to stdout. Returns True if any match is found.
    """
    found = False
    for path in files:
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for i, line in enumerate(text.splitlines(), start=1):
            if any(e in line for e in emojis):
                _out(f"{path}:{i}:{line}")
                found = True
    return found


def _find_needle_in_text(text: str, needle: str) -> list[tuple[int, str]]:
    """Return (lineno, line) pairs for every line containing needle."""
    return [(i, line) for i, line in enumerate(text.splitlines(), start=1) if needle in line]


def _find_needle_in_py_files(path: str, needle: str) -> list[tuple[Path, int, str]]:
    """Return (file, lineno, line) tuples for every occurrence of needle in .py files."""
    matches: list[tuple[Path, int, str]] = []
    for f in _iter_files_from_spec(path):
        if f.suffix != ".py":
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in _find_needle_in_text(text, needle):
            matches.append((f, lineno, line))
    return matches


def cmd_check_tmp_paths(path: str) -> int:
    """Implementation for `check-tmp-paths` subcommand.

    Verifies that no Python files contain hardcoded '/tmp/' paths.
    """
    _out("Checking for hardcoded /tmp/ paths...")
    matches = _find_needle_in_py_files(path, '"/tmp/')

    if not matches:
        _out("PASS No hardcoded /tmp/ paths found")
        return 0

    for f, i, line in matches:
        _out(f"{f}:{i}:{line}")

    _out("FAIL Hardcoded /tmp/ paths found - use tmp_path fixture instead")
    _out(f"FAIL Lint failed - {len(matches)} hardcoded /tmp/ paths found")
    _out("Fix: Replace hardcoded /tmp/ paths with pytest's tmp_path fixture")
    return 1


def _init_py_has_code(tree: ast.AST) -> bool:
    """Return True if the AST contains anything beyond docstrings."""
    for node in getattr(tree, "body", []):
        if isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant):
            continue
        return True
    return False


def _check_single_init_py(f: Path) -> tuple[bool, bool]:
    """Return (is_clean, has_documented_violation) for the __init__.py file.

    Args:
        f: Path to the __init__.py file

    Returns:
        tuple: (is_clean, has_documented_violation)
            - is_clean: True if file is empty or docstring-only
            - has_documented_violation: True if file contains the documented violation comment
    """
    try:
        if f.stat().st_size == 0:
            return True, False
        content = f.read_text(encoding="utf-8")
    except OSError:
        return True, False

    # Check for documented violation comment
    violation_comment = "# NOTE: Project standard violation - no code in __init__.py files"
    has_documented_violation = violation_comment in content

    try:
        tree = ast.parse(content)
    except SyntaxError as e:
        _err(f"ERROR: {f} has syntax error: {e}")
        return False, has_documented_violation

    if _init_py_has_code(tree):
        if has_documented_violation:
            _out(f"WARN: {f} contains documented code violation")
        else:
            _err(f"FAIL: {f} contains undocumented code beyond docstrings")
        return False, has_documented_violation
    return True, has_documented_violation


def _count_init_py_violations(path: str) -> tuple[int, int]:
    """Count errors and warnings in __init__.py files.

    Returns:
        tuple: (errors, warnings)
    """
    errors = 0
    warnings = 0

    for f in _iter_files_from_spec(path):
        if f.name == "__init__.py":
            is_clean, has_documented_violation = _check_single_init_py(f)
            if not is_clean:
                if has_documented_violation:
                    warnings += 1
                else:
                    errors += 1

    return errors, warnings


def cmd_check_init_py_clean(path: str) -> int:
    """Implementation for `check-init-py` subcommand."""
    _out("Checking __init__.py files for code violations...")

    errors, warnings = _count_init_py_violations(path)

    if errors == 0 and warnings == 0:
        _out("PASS All __init__.py files are clean (docstrings only)")
        return 0

    if errors > 0:
        _out(f"FAIL Found {errors} __init__.py file(s) with undocumented code violations")

    if warnings > 0:
        _out(f"WARN Found {warnings} __init__.py file(s) with documented code violations")

    # Return non-zero only for errors, not warnings
    return 1 if errors > 0 else 0


def _parse_emoji_map(env_value: str) -> dict[str, str]:
    """Parse the EMOJI_REPLACEMENTS_MAP env var into a dict."""
    replacements: dict[str, str] = {}
    for pair in (env_value or "").split():
        if ":" not in pair:
            continue
        emoji, replacement = pair.split(":", 1)
        replacements[emoji] = replacement
    return replacements


def cmd_fix_emojis(path: str) -> int:
    """Implementation for `fix-emojis` subcommand."""
    emoji_map_value = os.environ.get("EMOJI_REPLACEMENTS_MAP", "")
    replacements = _parse_emoji_map(emoji_map_value)

    if not replacements:
        _out("No EMOJI_REPLACEMENTS_MAP provided; nothing to do")
        return 0

    for p in _iter_files_from_spec(path):
        if _replace_emojis_in_file(p, replacements):
            _out(f"  - Emojis removed from {p}")

    return 0


def cmd_check_emojis(path: str) -> int:
    """Implementation for `check-emojis` subcommand.

    Uses EMOJI_REPLACEMENTS_MAP to determine which emojis to search for (the map
    keys). Exits non-zero if any of the configured emojis are found.
    """
    emoji_map_value = os.environ.get("EMOJI_REPLACEMENTS_MAP", "")
    replacements = _parse_emoji_map(emoji_map_value)
    emojis = [e for e in replacements if e]
    if not emojis:
        return 0

    emoji_found = False

    if _search_emojis_in_files(emojis, _iter_files_from_spec(path)):
        _out(f"FAIL Emojis found in {path}")
        emoji_found = True

    if not emoji_found:
        return 0

    _out("FAIL Emoji check failed - emojis found in codebase")
    return 1


def cmd_executable_exists(path: str) -> int:
    """Implementation for `executable-exists` subcommand.

    This is intended as a cross-platform replacement for Unix `command -v`.

    Returns:
    - 0 if the executable exists on PATH
    - 1 otherwise
    """
    return 0 if shutil.which(path) is not None else 1


def cmd_ensure_uv_tool(path: str) -> int:
    """Implementation for `ensure-uv-tool` subcommand.

    Ensures the given tool exists on PATH. If missing, attempts to install it
    with `uv tool install <tool>`.
    """
    if shutil.which(path) is not None:
        return 0

    proc = subprocess.run(
        ["uv", "tool", "install", path],
        check=False,
    )
    return proc.returncode


def cmd_run_pylint(path: str) -> int:
    """Implementation for `run-pylint` subcommand.

    Runs pylint via `uv run pylint`, applying pytest-friendly settings when
    linting tests.
    """
    argv = ["uv", "run", "pylint"]
    if path == "tests/":
        argv.append("--disable=redefined-outer-name")
    argv.append(path)
    proc = subprocess.run(argv, check=False)
    return proc.returncode


def main(argv: list[str]) -> int:
    """CLI entrypoint.

    Returns a process exit code.
    """
    parser = argparse.ArgumentParser(prog="task-lint-helper.py")
    sub = parser.add_subparsers(dest="command", required=True)

    dispatch = {
        "check-tmp-paths": cmd_check_tmp_paths,
        "check-init-py": cmd_check_init_py_clean,
        "check-emojis": cmd_check_emojis,
        "fix-emojis": cmd_fix_emojis,
        "executable-exists": cmd_executable_exists,
        "ensure-uv-tool": cmd_ensure_uv_tool,
        "run-pylint": cmd_run_pylint,
    }

    for command in dispatch:
        p = sub.add_parser(command)
        p.add_argument("path")

    args = parser.parse_args(argv)

    handler = dispatch.get(args.command)
    if handler is None:
        return 2

    return handler(args.path)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
