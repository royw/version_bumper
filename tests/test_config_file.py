# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from version_bumper.clibones.config_file import ConfigFile

# dummy test data, making sure to have a dict in a dict
data = {
    "Section1": {
        "field1": "value1",
        "field2": "",  # empty strings are OK
        "field3": "value3",
    },
    "Section2": {  # empty dicts are OK
    },
}


def test_config_file_save_load() -> None:
    """round trips a known set of data by saving it, then verifying it is the same when loaded."""
    config_file = ConfigFile()
    for extension in config_file.supported_extensions:
        with tempfile.TemporaryDirectory() as tmp:
            filepath = Path(tmp) / f"test_data{extension}"
            print(f"\nSaving {filepath}")
            config_file.save(filepath=filepath, config_dict=data)
            print(f"Loading {filepath}")
            config_dict = config_file.load(filepath=filepath)
            assert data == config_dict


def test_invalid_config_file_load() -> None:
    """
    Try loading an invalid config file (just a text file with random words) to verify a ValueError is raised.
    """
    config_file = ConfigFile()
    for extension in config_file.supported_extensions:
        with tempfile.TemporaryDirectory() as tmp:
            filepath = Path(tmp) / f"test_data{extension}"
            with filepath.open("w") as out_fp:
                for index in range(256):
                    out_fp.write(f"invalid_token_{index} ")

            with pytest.raises(ValueError):  # NOQA: PT011
                config_file.load(filepath=filepath)


def test_invalid_config_file_save() -> None:
    """
    Try saving an invalid config data to verify a ValueError is raised.
    """
    config_file = ConfigFile()
    for extension in config_file.supported_extensions:
        with tempfile.TemporaryDirectory() as tmp:
            filepath = Path(tmp) / f"test_data{extension}"
            with pytest.raises(ValueError):  # NOQA: PT011
                # intentionally using wrong type of data to force ValueError
                # noinspection PyTypeChecker
                config_file.save(filepath=filepath, config_dict="not a dict")  # type: ignore[arg-type]


def test_unsupported_config_file_format_save() -> None:
    """test saving with an unsupported config file extension."""
    config_file = ConfigFile()
    with pytest.raises(ValueError), tempfile.TemporaryDirectory() as tmp:  # NOQA: PT011
        config_file.save(filepath=Path(tmp) / "test_data.unsupported", config_dict=data)


def test_unsupported_config_file_format_load() -> None:
    """test loading with an unsupported config file extension."""
    config_file = ConfigFile()

    with pytest.raises(ValueError), tempfile.TemporaryDirectory() as tmp:  # NOQA: PT011
        config_file.load(filepath=Path(tmp) / "test_data.unsupported")


def test_missing_file_extension_save() -> None:
    """test saving without a config file extension."""
    config_file = ConfigFile()
    with pytest.raises(ValueError), tempfile.TemporaryDirectory() as tmp:  # NOQA: PT011
        config_file.save(filepath=Path(tmp) / "test_data", config_dict=data)


def test_missing_file_extension_load() -> None:
    """test loading without a config file extension."""
    config_file = ConfigFile()

    with pytest.raises(ValueError), tempfile.TemporaryDirectory() as tmp:  # NOQA: PT011
        config_file.load(filepath=Path(tmp) / "test_data")


def test_load_none_filepath() -> None:
    """loading a None filepath returns an empty dictionary."""
    assert ConfigFile().load(filepath=None) == {}


def test_save_unserializable_data() -> None:
    """saving data that cannot be serialized raises ValueError."""
    config_file = ConfigFile()
    bad_data = {"Section": {"key": object()}}
    for extension in config_file.supported_extensions:
        with pytest.raises(ValueError), tempfile.TemporaryDirectory() as tmp:  # NOQA: PT011
            config_file.save(filepath=Path(tmp) / f"test_data{extension}", config_dict=bad_data)


def test_parser_defaults_from_config_file() -> None:
    """--config file values in the section and persist_keys become parser defaults."""
    config_file = ConfigFile()
    config_file.section_name = "app"
    config_file.persist_keys = {"persisted", "a_path"}
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "app.toml"
        filepath.write_text('[app]\npersisted = "yes"\nignored = "no"\n[other]\npersisted = "nope"\n')

        _parser, remaining_args, defaults = config_file.parser(args=["--config", str(filepath), "--flag"])
        assert remaining_args == ["--flag"]
        assert defaults == {"persisted": "yes"}
        assert config_file.config_filepath == filepath


def test_parser_save_config_args() -> None:
    """--save-config and --save-config-as select the save destination."""
    config_file = ConfigFile()
    with tempfile.TemporaryDirectory() as tmp:
        default_path = Path(tmp) / "default.toml"
        config_file.default_config_file = default_path

        config_file.parser(args=["--save-config"])
        assert config_file.save_config_filepath == default_path

        save_as_path = Path(tmp) / "other.toml"
        config_file.parser(args=["--save-config-as", str(save_as_path)])
        assert config_file.save_config_filepath == save_as_path


def test_save_config_file() -> None:
    """persist_keys values are saved under the section; Path values are serialized as strings."""
    config_file = ConfigFile()
    config_file.section_name = "app"
    config_file.persist_keys = {"a_path", "a_str"}
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "saved.toml"
        config_file.save_config_filepath = filepath
        config_file.save_config_file({"a_path": Path("/some/dir"), "a_str": "value", "not_persisted": 42})
        assert config_file.load(filepath) == {"app": {"a_path": "/some/dir", "a_str": "value"}}


def test_json_load_not_a_dict() -> None:
    """a valid json file that is not a dict raises ValueError."""
    config_file = ConfigFile()
    with tempfile.TemporaryDirectory() as tmp:
        filepath = Path(tmp) / "test_data.json"
        filepath.write_text('["a", "list", "not", "a", "dict"]')
        with pytest.raises(ValueError, match="is not a dictionary"):
            config_file.load(filepath=filepath)
