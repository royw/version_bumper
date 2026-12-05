# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

"""Tests of the command functions called by the CLI, using a plain settings namespace."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from _pytest.capture import CaptureFixture
from loguru import logger

from version_bumper.commands import bump_command, get_command, release_command, set_command

NO_VERSIONS = "[project]\n[tool.poetry]\n"
NO_VERSION_ERROR = r"Unable to extract neither project\.version nor tool\.poetry\.version"


@pytest.fixture(autouse=True)
def log_to_stderr(capsys: CaptureFixture[Any]) -> Iterator[None]:  # noqa: ARG001
    """Send command output to stderr for capsys, and remove the handler afterwards.

    The sink looks up sys.stderr on every write: binding the stream when the handler is added
    captures a stream that pytest has closed by the time the test runs.
    """

    def write_to_current_stderr(message: str) -> None:
        sys.stderr.write(message)

    handler_id = logger.add(write_to_current_stderr, format="{message}", level="INFO")
    yield
    logger.remove(handler_id)


@pytest.fixture
def settings_for(tmp_path: Path) -> Callable[..., argparse.Namespace]:
    """Write a pyproject.toml with the given content and return settings pointing at it."""

    def _settings_for(content: str, **values: Any) -> argparse.Namespace:
        path = tmp_path / "pyproject.toml"
        path.write_text(content)
        defaults: dict[str, Any] = {"json": False, "text": False, "project": True, "poetry": True}
        return argparse.Namespace(pyproject_toml_path=path, **{**defaults, **values})

    return _settings_for


@pytest.mark.parametrize("command", [bump_command, release_command, set_command])
def test_no_versions(settings_for: Callable[..., argparse.Namespace], command: Callable[..., None]) -> None:
    settings = settings_for(NO_VERSIONS, part="minor", parts=["minor"], value="1", clear_right=False)
    with pytest.raises(ValueError, match=NO_VERSION_ERROR):
        command(settings)


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (
            '[project]\nversion = "1.2.3"\n[tool.poetry]\nversion = "2.3.4"\n',
            r"project\.version 1\.2\.3 does not match tool\.poetry\.version 2\.3\.4",
        ),
        (
            '[project]\n[tool.poetry]\nversion = "1.2.3"\n',
            r"project\.version None does not match tool\.poetry\.version",
        ),
    ],
    ids=["different", "no-project-version"],
)
def test_bump_mismatched_versions(settings_for: Callable[..., argparse.Namespace], content: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        bump_command(settings_for(content, parts=["minor"]))


def test_bump_without_poetry_version_does_not_create_it(
    settings_for: Callable[..., argparse.Namespace], capsys: CaptureFixture[Any]
) -> None:
    settings = settings_for('[project]\nversion = "1.2.3"\n[tool.poetry]\n', parts=["minor"])
    bump_command(settings)
    assert capsys.readouterr().err == "version: 1.3.0\n"
    assert settings.pyproject_toml_path.read_text() == '[project]\nversion = "1.3.0"\n[tool.poetry]\n'


def test_get_version_missing_key(settings_for: Callable[..., argparse.Namespace], capsys: CaptureFixture[Any]) -> None:
    get_command(settings_for('[project]\nversion = "1.2.3"\n'))
    err = capsys.readouterr().err
    assert '"tool.poetry.version" not found' in err
    assert "project.version: 1.2.3" in err


def test_get_version_none_found(settings_for: Callable[..., argparse.Namespace]) -> None:
    """get must fail (not print nothing and succeed) when no requested version exists."""
    with pytest.raises(
        ValueError, match=r"No version found in .* \(looked for project\.version, tool\.poetry\.version\)"
    ):
        get_command(settings_for('[project]\nname = "x"\n', text=True))


@pytest.mark.parametrize(
    ("start", "parts", "expected"),
    [
        ("1.0b2", ["minor", "a"], "1.1a1"),
        ("1.0", ["patch", "dev"], "1.0.1.dev1"),
        ("1.0", ["major", "rc"], "2.0rc1"),
        ("1.0b2", ["b"], "1.0b3"),
        ("1.0b2", ["rc"], "1.0rc1"),
        ("1.0b2", ["a", "minor"], "1.1"),
        ("1.0b2.dev3+x", ["dev"], "1.0b2.dev4"),
        ("1.0+foo9", ["local"], "1.0+foo10"),
    ],
)
def test_bump_parts_in_order(
    settings_for: Callable[..., argparse.Namespace],
    capsys: CaptureFixture[Any],
    start: str,
    parts: list[str],
    expected: str,
) -> None:
    """parts are bumped left to right; a local-label-only change is allowed."""
    settings = settings_for(f'[project]\nversion = "{start}"\n', parts=parts, project=True, poetry=False)
    bump_command(settings)
    assert capsys.readouterr().err == f"version: {expected}\n"
    assert settings.pyproject_toml_path.read_text() == f'[project]\nversion = "{expected}"\n'


@pytest.mark.parametrize(
    ("start", "parts", "message"),
    [
        (
            "1.0b2",
            ["a"],
            (
                r'^1\.0b2 -> 1\.0a1 would lower the version\. Also bump a release part, ex: "bump minor a" -> 1\.1a1, '
                r'or set the version exactly with: "version 1\.0a1"$'
            ),
        ),
        ("1.0", ["rc"], r'^1\.0 -> 1\.0rc1 would lower .* "bump minor rc" -> 1\.1rc1, .* "version 1\.0rc1"$'),
        ("1.0", ["dev"], r'^1\.0 -> 1\.0\.dev1 would lower .* "bump minor dev" -> 1\.1\.dev1, '),
        ("1.0.post1", ["dev"], r"^1\.0\.post1 -> 1\.0\.post1\.dev1 would lower "),
        ("1.0b2+x", ["a"], r"^1\.0b2\+x -> 1\.0a1 would lower "),
        ("1.0rc1", ["b", "a"], r'^1\.0rc1 -> 1\.0a1 would lower .* "bump minor b a" -> 1\.1a1, '),
    ],
)
def test_bump_refuses_to_lower_the_version(
    settings_for: Callable[..., argparse.Namespace], start: str, parts: list[str], message: str
) -> None:
    """a bump that lowers the version is refused, and the file is left unchanged."""
    content = f'[project]\nversion = "{start}"\n'
    settings = settings_for(content, parts=parts, project=True, poetry=False)
    with pytest.raises(ValueError, match=message):
        bump_command(settings)
    assert settings.pyproject_toml_path.read_text() == content
