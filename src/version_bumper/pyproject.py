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
    @staticmethod
    def __lookup_key(doc: TOMLDocument, key_dot_notation: str) -> Any:
        """
        Traverse the document for the dotted key, returning None if any segment is missing.
        """
        field: Any = doc
        for key in key_dot_notation.split("."):
            if field is None:
                break
            field = field.get(key)
        return field

    @classmethod
    def load_version(cls, pyproject_toml_path: Path, key_dot_notation_list: list[str]) -> list[Version | None]:
        """
        Load the versions specified by a list of dotted keys from the pyproject.toml file.
        """
        try:
            with pyproject_toml_path.open(encoding="utf-8") as f:
                doc: TOMLDocument = tomlkit.load(f)
        except FileNotFoundError as ex:
            errmsg = f'Unable to open "{pyproject_toml_path}" for loading - File not found.'
            raise FileNotFoundError(errmsg) from ex
        return [
            Version(field) if (field := cls.__lookup_key(doc, key_dot_notation)) is not None else None
            for key_dot_notation in key_dot_notation_list
        ]

    @staticmethod
    def __set_key_version(
        doc: TOMLDocument, pyproject_toml_path: Path, key_dot_notation: str, version: Version
    ) -> None:
        """
        Update the leaf of the given dotted key to the version string.

        raises: ValueError if the dotted key's parent table does not exist.
        """
        *parents, leaf = key_dot_notation.split(".")
        field: Any = doc
        for key in parents:
            field = field.get(key) if field is not None and hasattr(field, "get") else None
        if field is None:
            errmsg = f'Unable to save "{key_dot_notation}": table not found in "{pyproject_toml_path}"'
            raise ValueError(errmsg)
        field.update({leaf: str(version)})

    @staticmethod
    def __write_atomic(path: Path, content: str) -> None:
        """
        Write to a temporary file, then atomically "switch" it with the original using rename.
        """
        temp_name: Path | None = None
        try:
            with tempfile.NamedTemporaryFile("wt", dir=path.parent, delete=False) as tf:
                temp_name = Path(tf.name)
                tf.write(content)
            temp_name.replace(path)
            temp_name = None
        finally:
            if temp_name is not None:
                temp_name.unlink(missing_ok=True)

    @classmethod
    def save_version(cls, pyproject_toml_path: Path, key_dot_notation_list: list[str], version: Version) -> None:
        """
        Save the version to each of the dotted keys in the given list to the pyproject.toml file.
        """
        try:
            with pyproject_toml_path.open(encoding="utf-8") as f:
                doc: TOMLDocument = tomlkit.load(f)
            for key_dot_notation in key_dot_notation_list:
                cls.__set_key_version(doc, pyproject_toml_path, key_dot_notation, version)
            cls.__write_atomic(pyproject_toml_path, tomlkit.dumps(doc))
        except FileNotFoundError as ex:
            errmsg = f'Unable to open "{pyproject_toml_path}" for saving - File not found.'
            raise FileNotFoundError(errmsg) from ex
