# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

"""
This is a sanity check to make sure versions are working as expected.
The definitive source of the version is project.version in pyproject.toml.
The package's __version__ and the CLI --version output must match it.
"""

from __future__ import annotations

import contextlib
from collections.abc import Generator
from pathlib import Path
from typing import Any

import tomlkit
from _pytest.capture import CaptureFixture

import version_bumper
from version_bumper.__main__ import main


@contextlib.contextmanager
def pyproject() -> Generator[dict[str, Any]]:
    path = Path(__file__).parent.parent / "pyproject.toml"
    with path.open() as fp:
        yield tomlkit.loads(fp.read()).value


def test_project_versions_are_in_sync() -> None:
    """Checks if the pyproject.toml:project.version and package.__init__.py __version__ are in sync."""

    with pyproject() as data:
        assert version_bumper.__version__ == data["project"]["version"]


def test_cli_versions_are_in_sync(capsys: CaptureFixture[Any]) -> None:
    """Checks if the CLI --version output is in sync with pyproject.toml."""

    with pyproject() as data:
        assert main(["--version"]) == 0
        captured = capsys.readouterr()
        assert data["project"]["version"] in captured.out
