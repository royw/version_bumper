# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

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


def test_setup_bad_logfile() -> None:
    """an unopenable logfile logs an error instead of raising"""
    settings = argparse.Namespace(loglevel="INFO", debug=False, quiet=False, logfile="/nonexistent-dir/file.log")
    LoggerControl.setup(settings)


def test_setup_logfile() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        logfile = Path(tmp) / "test.log"
        settings = argparse.Namespace(loglevel="INFO", debug=False, quiet=False, logfile=str(logfile))
        LoggerControl.setup(settings)
