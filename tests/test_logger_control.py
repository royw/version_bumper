# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from _pytest.capture import CaptureFixture
from loguru import logger

from version_bumper.clibones.logger_control import LoggerControl


def test_setup_loglevels() -> None:
    settings = argparse.Namespace(loglevel="WARNING", debug=False, quiet=False, logfile=None)
    LoggerControl.setup(settings)
    assert settings.loglevel == "WARNING"

    settings = argparse.Namespace(loglevel="WARNING", debug=True, quiet=False, logfile=None)
    LoggerControl.setup(settings)
    assert settings.loglevel == "DEBUG"

    settings = argparse.Namespace(loglevel="WARNING", debug=True, quiet=True, logfile=None)
    LoggerControl.setup(settings)
    assert settings.loglevel == "ERROR"


def test_setup_invalid_loglevel() -> None:
    """an invalid loglevel falls back to INFO"""
    settings = argparse.Namespace(loglevel="BOGUS", debug=False, quiet=False, logfile=None)
    LoggerControl.setup(settings)
    assert settings.loglevel == "INFO"


def test_setup_bad_logfile(capsys: CaptureFixture[Any]) -> None:
    """an unopenable logfile logs an error instead of raising"""
    settings = argparse.Namespace(loglevel="INFO", debug=False, quiet=False, logfile="/nonexistent-dir/file.log")
    LoggerControl.setup(settings)
    assert "/nonexistent-dir/file.log" in capsys.readouterr().out


def test_setup_logfile(tmp_path: Path) -> None:
    """messages at or above the loglevel are written to the logfile"""
    logfile = tmp_path / "test.log"
    settings = argparse.Namespace(loglevel="INFO", debug=False, quiet=False, logfile=str(logfile))
    LoggerControl.setup(settings)
    logger.info("written to the logfile")
    logger.debug("below the loglevel")
    logger.complete()
    text = logfile.read_text()
    assert "written to the logfile" in text
    assert "below the loglevel" not in text
