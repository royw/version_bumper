# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest
from _pytest.capture import CaptureFixture
from loguru import logger

from version_bumper.commands import bump_command, get_command, release_command, set_command


def test_bump_version_no_versions() -> None:
    logger.add(sys.stderr, format="{time} {level} {message}", level="INFO")
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_pyproject.toml"
        with filepath.open("w") as f:
            f.write("[project]\n[tool.poetry]\n")
        settings = argparse.Namespace()
        settings.pyproject_toml_path = filepath
        settings.part = "minor"
        with pytest.raises(ValueError, match=r"Unable to extract neither project\.version nor tool\.poetry\.version"):
            bump_command(settings)


def test_bump_version_different_versions() -> None:
    logger.add(sys.stderr, format="{time} {level} {message}", level="INFO")
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_pyproject.toml"
        with filepath.open("w") as f:
            f.write('[project]\nversion = "1.2.3"\n[tool.poetry]\nversion = "2.3.4"\n')
        settings = argparse.Namespace()
        settings.pyproject_toml_path = filepath
        settings.part = "minor"
        with pytest.raises(ValueError, match=r"project\.version 1\.2\.3 does not match tool\.poetry\.version 2\.3\.4"):
            bump_command(settings)


def test_bump_version_no_project_version() -> None:
    logger.add(sys.stderr, format="{time} {level} {message}", level="INFO")
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_pyproject.toml"
        with filepath.open("w") as f:
            f.write('[project]\n[tool.poetry]\nversion = "1.2.3"\n')
        settings = argparse.Namespace()
        settings.pyproject_toml_path = filepath
        settings.part = "minor"
        with pytest.raises(ValueError, match=r"project\.version None does not match tool\.poetry\.version"):
            bump_command(settings)


def test_bump_version_no_poetry_version(capsys: CaptureFixture[Any]) -> None:
    logger.add(sys.stderr, format="{time} {level} {message}", level="INFO")
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_pyproject.toml"
        with filepath.open("w") as f:
            f.write('[project]\nversion = "1.2.3"\n[tool.poetry]\n')
        settings = argparse.Namespace()
        settings.pyproject_toml_path = filepath
        settings.part = "minor"
        settings.json = False
        settings.text = False
        bump_command(settings)
        captured = capsys.readouterr()
        assert "1.3.0" in captured.err


def test_release_version_no_versions() -> None:
    logger.add(sys.stderr, format="{time} {level} {message}", level="INFO")
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_pyproject.toml"
        with filepath.open("w") as f:
            f.write("[project]\n[tool.poetry]\n")
        settings = argparse.Namespace()
        settings.pyproject_toml_path = filepath
        settings.part = "minor"
        with pytest.raises(ValueError, match=r"Unable to extract neither project\.version nor tool\.poetry\.version"):
            release_command(settings)


def test_get_version_missing_key(capsys: CaptureFixture[Any]) -> None:
    logger.add(sys.stderr, format="{time} {level} {message}", level="INFO")
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_pyproject.toml"
        with filepath.open("w") as f:
            f.write('[project]\nversion = "1.2.3"\n')
        settings = argparse.Namespace()
        settings.pyproject_toml_path = filepath
        settings.project = True
        settings.poetry = True
        settings.json = False
        settings.text = False
        get_command(settings)
        captured = capsys.readouterr()
        assert "tool.poetry.version" in captured.err
        assert "not found" in captured.err
        assert "project.version: 1.2.3" in captured.err


def test_set_version_part_no_versions() -> None:
    logger.add(sys.stderr, format="{time} {level} {message}", level="INFO")
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_pyproject.toml"
        with filepath.open("w") as f:
            f.write("[project]\n[tool.poetry]\n")
        settings = argparse.Namespace()
        settings.pyproject_toml_path = filepath
        settings.part = "minor"
        with pytest.raises(ValueError, match=r"Unable to extract neither project\.version nor tool\.poetry\.version"):
            set_command(settings)


def test_get_version_none_found(tmp_path: Path) -> None:
    """get must fail (not print nothing and succeed) when no requested version exists."""
    filepath = tmp_path / "test_pyproject.toml"
    filepath.write_text('[project]\nname = "x"\n')
    settings = argparse.Namespace()
    settings.pyproject_toml_path = filepath
    settings.project = True
    settings.poetry = True
    settings.json = False
    settings.text = True
    with pytest.raises(
        ValueError, match=r"No version found in .* \(looked for project\.version, tool\.poetry\.version\)"
    ):
        get_command(settings)
