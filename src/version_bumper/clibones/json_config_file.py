# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from version_bumper.clibones.config_file_base import ConfigFileBase


class JsonConfigFile(ConfigFileBase):
    @staticmethod
    def register(config_file: Any) -> None:
        config_file.register(".json", JsonConfigFile.load, JsonConfigFile.save)

    @staticmethod
    def load(filepath: Path) -> dict[str, Any]:
        with filepath.open(encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
            errmsg = f'Data loaded from "{filepath}" is not a dictionary.'
            raise ValueError(errmsg)

    @staticmethod
    def save(filepath: Path, config_dict: dict[str, Any]) -> None:
        # write to temporary file then atomically "switch" it with the original using rename.
        temp_name: Path | None = None
        try:
            with tempfile.NamedTemporaryFile("wt", dir=filepath.parent, delete=False) as tf:
                temp_name = Path(tf.name)
                tf.write(json.dumps(config_dict))
            temp_name.replace(filepath)
            temp_name = None
        finally:
            if temp_name is not None:
                temp_name.unlink(missing_ok=True)
