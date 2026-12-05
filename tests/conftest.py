# SPDX-FileCopyrightText: 2026 Roy Wright
#
# SPDX-License-Identifier: MIT

"""Shared test fixtures."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from loguru import logger


@pytest.fixture(autouse=True)
def isolated_home(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point HOME at an empty directory.

    The CLI reads ~/.config/version_bumper.toml on every run, so without this a developer's own
    config (for example loglevel = "WARNING") would change test results, and --save-config
    would write into their home directory.
    """
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))


@pytest.fixture(autouse=True)
def remove_log_handlers() -> Iterator[None]:
    """Remove every loguru handler after each test.

    main() replaces loguru's handlers with one bound to the sys.stdout of the moment, which in
    a test is pytest's capture stream; it is closed when the test ends.  Left in place, a later
    test in the same worker logs to the closed stream and its output is lost.
    """
    yield
    logger.remove()
