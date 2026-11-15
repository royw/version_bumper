# SPDX-FileCopyrightText: 2024 Roy Wright
# SPDX-FileCopyrightText: 2025 Roy Wright
# SPDX-FileCopyrightText: 2026 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import tomlkit
from tomlkit import TOMLDocument

from version_bumper.version import Version


class PyProject:
    @classmethod
    def load_version(cls, pyproject_toml_path: Path, key_dot_notation_list: list[str]) -> list[Version | None]:
        """
        Load the versions specified by a list of dotted keys from the pyproject.toml file.
        """
        versions: list[Version | None] = []
        try:
            with pyproject_toml_path.open(encoding="utf-8") as f:
                doc: TOMLDocument = tomlkit.load(f)
                for key_dot_notation in key_dot_notation_list:
                    field: Any = doc
                    for key in key_dot_notation.split("."):
                        if field is None:
                            break
                        field = field.get(key)
                    versions.append(Version(field) if field is not None else None)
        except FileNotFoundError as ex:
            errmsg = f'Unable to open "{pyproject_toml_path}" for loading - File not found.'
            raise FileNotFoundError(errmsg) from ex
        return versions

    @classmethod
    def save_version(cls, pyproject_toml_path: Path, key_dot_notation_list: list[str], version: Version) -> None:
        """
        Save the version to each of the dotted keys in the given list to the pyproject.toml file.
        """
        try:
            with pyproject_toml_path.open(encoding="utf-8") as f:
                doc: TOMLDocument = tomlkit.load(f)
                for key_dot_notation in key_dot_notation_list:
                    *parents, leaf = key_dot_notation.split(".")
                    field: Any = doc
                    for key in parents:
                        field = field.get(key) if field is not None and hasattr(field, "get") else None
                    if field is None:
                        errmsg = f'Unable to save "{key_dot_notation}": table not found in "{pyproject_toml_path}"'
                        raise ValueError(errmsg)
                    field.update({leaf: str(version)})

            # write to a temporary file, then atomically "switch" it with the original using rename.
            temp_name: Path | None = None
            try:
                with tempfile.NamedTemporaryFile("wt", dir=pyproject_toml_path.parent, delete=False) as tf:
                    temp_name = Path(tf.name)
                    tf.write(tomlkit.dumps(doc))
                temp_name.replace(pyproject_toml_path)
                temp_name = None
            finally:
                if temp_name is not None:
                    temp_name.unlink(missing_ok=True)
        except FileNotFoundError as ex:
            errmsg = f'Unable to open "{pyproject_toml_path}" for saving - File not found.'
            raise FileNotFoundError(errmsg) from ex
