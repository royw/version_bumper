# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT
#
# NOTE: Project standard violation - no code in __init__.py files

"""
version_bumper reads and updates the version in a pyproject.toml file, following the
PyPA version specifiers specification (PEP 440):

    [N!]N(.N)*[{a|b|rc}N][.postN][.devN][+local]

project.version is always updated.  tool.poetry.version is updated too when it already
exists, but is never created.

Commands:

    get                 show the version (--project, --poetry, or --all [default])
    version VALUE       set the whole version, ex: version 1.2.3rc1
    bump PART [PART...] increment each part in order, resetting the parts to its right
                        (epoch, major, minor, patch, a, b, rc, post, dev, local).
                        The result must be higher than the current version, so a
                        pre-release of a release needs a release part first:
                        1.0 bump minor a -> 1.1a1, 1.0 bump patch dev -> 1.0.1.dev1
    set PART VALUE      set one part, ex: set rc 2 (--clear-right resets the parts to its right)
    release             drop the pre, post, dev, and local parts, ex: 1.2.3rc1 -> 1.2.3

Output is human readable by default, or use --json or --text (one value per line, for scripts).
Use --pyproject PATH to work on a file other than ./pyproject.toml.
"""

from __future__ import annotations

from importlib import metadata
from pathlib import Path

import tomlkit

try:
    # this assumes running in an installed package
    __version__ = metadata.version(__package__)
except metadata.PackageNotFoundError:
    # this should only ever happen in the development environment,
    # so ok to assume location of pyproject.toml file.
    # Also assume src/package file layout and this file is in src/package
    # and pyproject is in the parent directory of src
    # ../../pyproject.toml
    pyproject_path = Path(__file__).parent.parent.parent / "pyproject.toml"
    with pyproject_path.open() as fp:
        data = tomlkit.loads(fp.read()).value
        version = data.get("project", {}).get("version") or data.get("tool", {}).get("poetry", {}).get("version")
        __version__ = f"{version or '0.0.0'}.dev0"
