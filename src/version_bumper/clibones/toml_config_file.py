# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import tomlkit

from version_bumper.clibones.config_file_base import ConfigFileBase


class TomlConfigFile(ConfigFileBase):
    @staticmethod
    def register(config_file: Any) -> None:
        config_file.register(".toml", TomlConfigFile.load, TomlConfigFile.save)
        config_file.register(".tml", TomlConfigFile.load, TomlConfigFile.save)

    @staticmethod
    def load(filepath: Path) -> dict[str, Any]:
        with filepath.open(encoding="utf-8") as f:
            data: dict[str, Any] = tomlkit.load(f).value
            return data

    @staticmethod
    def save(filepath: Path, config_dict: dict[str, Any]) -> None:
        # write to temporary file then atomically "switch" it with the original using rename.
        temp_name: Path | None = None
        try:
            with tempfile.NamedTemporaryFile("wt", dir=filepath.parent, delete=False) as tf:
                temp_name = Path(tf.name)
                tf.write(tomlkit.dumps(config_dict))
            temp_name.replace(filepath)
            temp_name = None
        finally:
            if temp_name is not None:
                temp_name.unlink(missing_ok=True)
