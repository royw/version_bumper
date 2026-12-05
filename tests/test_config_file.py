# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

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


@pytest.mark.parametrize("extension", ConfigFile().supported_extensions)
def test_config_file_save_load(tmp_path: Path, extension: str) -> None:
    """round trips a known set of data by saving it, then verifying it is the same when loaded."""
    config_file = ConfigFile()
    filepath = tmp_path / f"test_data{extension}"
    config_file.save(filepath=filepath, config_dict=data)
    assert config_file.load(filepath=filepath) == data


@pytest.mark.parametrize("extension", ConfigFile().supported_extensions)
def test_invalid_config_file_load(tmp_path: Path, extension: str) -> None:
    """Loading an invalid config file (a text file with random words) raises ValueError."""
    filepath = tmp_path / f"test_data{extension}"
    filepath.write_text("".join(f"invalid_token_{index} " for index in range(256)))
    with pytest.raises(ValueError, match=r"The config file \(.*test_data.*\) could not be loaded"):
        ConfigFile().load(filepath=filepath)


@pytest.mark.parametrize("extension", ConfigFile().supported_extensions)
def test_invalid_config_file_save(tmp_path: Path, extension: str) -> None:
    """Saving config data that is not a dict raises ValueError."""
    with pytest.raises(ValueError):  # NOQA: PT011
        # intentionally using wrong type of data to force ValueError
        # noinspection PyTypeChecker
        ConfigFile().save(filepath=tmp_path / f"test_data{extension}", config_dict="not a dict")  # type: ignore[arg-type]


@pytest.mark.parametrize("filename", ["test_data.unsupported", "test_data"], ids=["unsupported", "no-extension"])
def test_unsupported_config_file_extension_save(tmp_path: Path, filename: str) -> None:
    """saving with an unsupported or missing config file extension raises ValueError."""
    with pytest.raises(ValueError):  # NOQA: PT011
        ConfigFile().save(filepath=tmp_path / filename, config_dict=data)


@pytest.mark.parametrize("filename", ["test_data.unsupported", "test_data"], ids=["unsupported", "no-extension"])
def test_unsupported_config_file_extension_load(tmp_path: Path, filename: str) -> None:
    """loading with an unsupported or missing config file extension raises ValueError."""
    with pytest.raises(ValueError):  # NOQA: PT011
        ConfigFile().load(filepath=tmp_path / filename)


def test_load_none_filepath() -> None:
    """loading a None filepath returns an empty dictionary."""
    assert ConfigFile().load(filepath=None) == {}


@pytest.mark.parametrize("extension", ConfigFile().supported_extensions)
def test_save_unserializable_data(tmp_path: Path, extension: str) -> None:
    """saving data that cannot be serialized raises ValueError."""
    with pytest.raises(ValueError):  # NOQA: PT011
        ConfigFile().save(filepath=tmp_path / f"test_data{extension}", config_dict={"Section": {"key": object()}})


def test_parser_defaults_from_config_file(tmp_path: Path) -> None:
    """--config file values in the section and persist_keys become parser defaults."""
    config_file = ConfigFile()
    config_file.section_name = "app"
    config_file.persist_keys = {"persisted", "a_path"}
    filepath = tmp_path / "app.toml"
    filepath.write_text('[app]\npersisted = "yes"\nignored = "no"\n[other]\npersisted = "nope"\n')

    _parser, remaining_args, defaults = config_file.parser(args=["--config", str(filepath), "--flag"])
    assert remaining_args == ["--flag"]
    assert defaults == {"persisted": "yes"}
    assert config_file.config_filepath == filepath


def test_parser_save_config_args(tmp_path: Path) -> None:
    """--save-config and --save-config-as select the save destination."""
    config_file = ConfigFile()
    default_path = tmp_path / "default.toml"
    config_file.default_config_file = default_path

    config_file.parser(args=["--save-config"])
    assert config_file.save_config_filepath == default_path

    save_as_path = tmp_path / "other.toml"
    config_file.parser(args=["--save-config-as", str(save_as_path)])
    assert config_file.save_config_filepath == save_as_path


def test_save_config_file(tmp_path: Path) -> None:
    """persist_keys values are saved under the section; Path values are serialized as strings."""
    config_file = ConfigFile()
    config_file.section_name = "app"
    config_file.persist_keys = {"a_path", "a_str"}
    filepath = tmp_path / "saved.toml"
    config_file.save_config_filepath = filepath
    config_file.save_config_file({"a_path": Path("/some/dir"), "a_str": "value", "not_persisted": 42})
    assert config_file.load(filepath) == {"app": {"a_path": "/some/dir", "a_str": "value"}}


def test_json_load_not_a_dict(tmp_path: Path) -> None:
    """a valid json file that is not a dict raises ValueError."""
    filepath = tmp_path / "test_data.json"
    filepath.write_text('["a", "list", "not", "a", "dict"]')
    with pytest.raises(ValueError, match="is not a dictionary"):
        ConfigFile().load(filepath=filepath)


def test_missing_config_file_gives_no_defaults(tmp_path: Path) -> None:
    """--config naming a file that does not exist is not an error; it just supplies no defaults."""
    config_file = ConfigFile()
    config_file.section_name = "app"
    _parser, _remaining, defaults = config_file.parser(args=["--config", str(tmp_path / "missing.toml")])
    assert defaults == {}


def test_config_file_without_section_gives_no_defaults(tmp_path: Path) -> None:
    config_file = ConfigFile()
    config_file.section_name = "app"
    config_file.persist_keys = {"persisted"}
    filepath = tmp_path / "other.toml"
    filepath.write_text('[other]\npersisted = "yes"\n')
    _parser, _remaining, defaults = config_file.parser(args=["--config", str(filepath)])
    assert defaults == {}


def test_save_config_file_without_persist_keys(tmp_path: Path) -> None:
    """with no persist_keys, an empty section is saved."""
    config_file = ConfigFile()
    config_file.section_name = "app"
    config_file.save_config_filepath = tmp_path / "saved.toml"
    config_file.save_config_file({"a_str": "value"})
    assert config_file.load(config_file.save_config_filepath) == {"app": {}}


def test_no_config_file_gives_no_defaults() -> None:
    """without --config or a default config file there is nothing to load."""
    _parser, _remaining, defaults = ConfigFile().parser(args=[])
    assert defaults == {}
