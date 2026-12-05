# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

"""default tests for info_control.py"""

from __future__ import annotations

from importlib.metadata import version

import version_bumper
from version_bumper.clibones.info_control import InfoControl


def test_version() -> None:
    info_control = InfoControl(app_package="version_bumper")
    assert info_control._load_version() == version("version_bumper")


def test_default_version() -> None:
    info_control = InfoControl(app_package=".")
    assert info_control._load_version() == InfoControl.DEFAULT_VERSION


def test_longhelp() -> None:
    info_control = InfoControl(app_package="version_bumper")
    assert info_control._load_longhelp() == version_bumper.__doc__


def test_default_longhelp() -> None:
    info_control = InfoControl(app_package=".")
    assert info_control._load_longhelp() == ("Long Help not available.  Please add docstring to ..__init__.py")


def test_no_app_package() -> None:
    assert InfoControl(app_package=None)._load_version() == InfoControl.DEFAULT_VERSION
