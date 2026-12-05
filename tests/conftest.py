# SPDX-FileCopyrightText: 2026 Roy Wright
#
# SPDX-License-Identifier: MIT

"""Shared test fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def isolated_home(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point HOME at an empty directory.

    The CLI reads ~/.config/version_bumper.toml on every run, so without this a developer's own
    config (for example loglevel = "WARNING") would change test results, and --save-config
    would write into their home directory.
    """
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))
