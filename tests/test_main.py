# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

"""End-to-end tests of the version_bumper command line interface."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pytest
from _pytest.capture import CaptureFixture

from version_bumper.__main__ import Settings, main
from version_bumper.clibones.application_settings import ApplicationSettings
from version_bumper.pyproject import PyProject
from version_bumper.version import Version

tests_dir = Path(__file__).parent
good_pyproject_toml_path = tests_dir / "good_pyproject.toml"

STARTING_VERSION_STR = "0.1.1a2.post1.dev2+foo0123"

Run = Callable[..., tuple[int, str]]


@pytest.fixture
def pyproject(tmp_path: Path) -> Path:
    """A private copy of good_pyproject.toml with both versions set to STARTING_VERSION_STR."""
    path = tmp_path / "pyproject.toml"
    shutil.copy(good_pyproject_toml_path, path)
    PyProject.save_version(
        pyproject_toml_path=path,
        key_dot_notation_list=["project.version", "tool.poetry.version"],
        version=Version(STARTING_VERSION_STR),
    )
    return path


@pytest.fixture
def run(capsys: CaptureFixture[Any], pyproject: Path) -> Run:
    """Run the CLI against the pyproject fixture, returning (exit code, stdout)."""

    def _run(*args: str) -> tuple[int, str]:
        capsys.readouterr()
        exit_code = main([*args, "--pyproject", str(pyproject)])
        return exit_code, capsys.readouterr().out

    return _run


# app options


def test_main_version(capsys: CaptureFixture[Any]) -> None:
    assert main(["--version"]) == 0
    assert version("version_bumper") in capsys.readouterr().out


def test_main_longhelp(capsys: CaptureFixture[Any]) -> None:
    assert main(["--longhelp"]) == 0
    out = capsys.readouterr().out
    assert "Commands:" in out
    assert "bump PART" in out


def test_main_help(capsys: CaptureFixture[Any]) -> None:
    # --help is handled by argparse, which exits
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "--version" in capsys.readouterr().out


def test_invalid_loglevel(capsys: CaptureFixture[Any]) -> None:
    with pytest.raises(SystemExit):
        main(["--loglevel", "1"])
    assert "error: argument --loglevel:" in capsys.readouterr().err


def test_logfile(tmp_path: Path) -> None:
    filepath = tmp_path / "test_logfile.log"
    assert main(["--longhelp", "--logfile", str(filepath)]) == 0
    assert filepath.is_file()
    assert "Commands:" in filepath.read_text()


# command: get


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ([], {"project.version": STARTING_VERSION_STR, "tool.poetry.version": STARTING_VERSION_STR}),
        (["--project"], {"project.version": STARTING_VERSION_STR}),
        (["--poetry"], {"tool.poetry.version": STARTING_VERSION_STR}),
    ],
    ids=["both", "project", "poetry"],
)
def test_get_json(run: Run, flags: list[str], expected: dict[str, str]) -> None:
    exit_code, out = run("get", "--json", *flags)
    assert exit_code == 0
    assert json.loads(out) == expected


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (["--text"], f"{STARTING_VERSION_STR}\n{STARTING_VERSION_STR}\n"),
        (["--text", "--project"], f"{STARTING_VERSION_STR}\n"),
        (["--text", "--poetry"], f"{STARTING_VERSION_STR}\n"),
        ([], f"project.version: {STARTING_VERSION_STR}\ntool.poetry.version: {STARTING_VERSION_STR}\n"),
        (["--project"], f"project.version: {STARTING_VERSION_STR}\n"),
        (["--poetry"], f"tool.poetry.version: {STARTING_VERSION_STR}\n"),
    ],
    ids=["text-both", "text-project", "text-poetry", "both", "project", "poetry"],
)
def test_get(run: Run, flags: list[str], expected: str) -> None:
    assert run("get", *flags) == (0, expected)


def test_get_no_version_exits_nonzero(tmp_path: Path) -> None:
    """A pyproject.toml without any version makes `get` exit 1 so scripts notice."""
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nname = "x"\n')
    assert main(["get", "--text", "--project", "--pyproject", str(path)]) == 1


# command: bump


@pytest.mark.parametrize(
    ("part", "first", "second"),
    [
        ("epoch", f"1!{STARTING_VERSION_STR}", f"2!{STARTING_VERSION_STR}"),
        ("major", "1.0.0", "2.0.0"),
        ("minor", "0.2.0", "0.3.0"),
        ("patch", "0.1.2", "0.1.3"),
        ("a", "0.1.1a3", "0.1.1a4"),
        ("b", "0.1.1b1", "0.1.1b2"),
        ("rc", "0.1.1rc1", "0.1.1rc2"),
        ("post", "0.1.1a2.post2", "0.1.1a2.post3"),
        ("dev", "0.1.1a2.post1.dev3", "0.1.1a2.post1.dev4"),
        ("local", "0.1.1a2.post1.dev2+foo0124", "0.1.1a2.post1.dev2+foo0125"),
    ],
)
def test_bump(run: Run, part: str, first: str, second: str) -> None:
    """Bumping twice increments the part each time and saves the result."""
    assert run("bump", part) == (0, f"version: {first}\n")
    assert run("bump", part) == (0, f"version: {second}\n")


# command: set


@pytest.mark.parametrize(
    ("part", "value", "expected", "expected_clear_right"),
    [
        ("epoch", "2", "2!0.1.1a2.post1.dev2+foo0123", "2!0.0.0"),
        ("major", "2", "2.1.1a2.post1.dev2+foo0123", "2.0.0"),
        ("minor", "2", "0.2.1a2.post1.dev2+foo0123", "0.2.0"),
        ("patch", "2", "0.1.2a2.post1.dev2+foo0123", "0.1.2"),
        ("a", "4", "0.1.1a4.post1.dev2+foo0123", "0.1.1a4"),
        ("b", "4", "0.1.1b4.post1.dev2+foo0123", "0.1.1b4"),
        ("rc", "4", "0.1.1rc4.post1.dev2+foo0123", "0.1.1rc4"),
        ("post", "4", "0.1.1a2.post4.dev2+foo0123", "0.1.1a2.post4"),
        ("dev", "4", "0.1.1a2.post1.dev4+foo0123", "0.1.1a2.post1.dev4"),
        ("local", "ubuntu-1", "0.1.1a2.post1.dev2+ubuntu.1", "0.1.1a2.post1.dev2+ubuntu.1"),
    ],
)
@pytest.mark.parametrize("clear_right", [False, True], ids=["keep-right", "clear-right"])
def test_set(run: Run, part: str, value: str, expected: str, expected_clear_right: str, clear_right: bool) -> None:
    flags = ["--clear-right"] if clear_right else []
    result = expected_clear_right if clear_right else expected
    assert run("set", part, value, *flags) == (0, f"version: {result}\n")


def test_set_no_arguments(capsys: CaptureFixture[Any]) -> None:
    """argparse exits when the required part argument is missing"""
    with pytest.raises(SystemExit) as e:
        main(["set"])
    assert e.value.code == 2
    assert "Version Bumper set: error:" in capsys.readouterr().err


# command: version


def test_version(run: Run) -> None:
    """Setting the version updates both project.version and tool.poetry.version."""
    assert run("version", "2!1.2rc3") == (0, "version: 2!1.2rc3\n")
    assert run("get", "--project", "--text") == (0, "2!1.2rc3\n")
    assert run("get", "--poetry", "--text") == (0, "2!1.2rc3\n")


def test_invalid_version(run: Run) -> None:
    assert run("version", "1.2.3.") == (1, "Invalid version string: 1.2.3.\n")


def test_version_no_arguments(run: Run) -> None:
    exit_code, out = run("version")
    assert exit_code == 1
    assert "Invalid version string" in out


# command: release


def test_release(run: Run) -> None:
    assert run("release") == (0, "version: 0.1.1\n")


# output formats


@pytest.mark.parametrize(
    ("command", "expected_version"),
    [
        (["bump", "minor"], "0.2.0"),
        (["set", "rc", "4"], "0.1.1rc4.post1.dev2+foo0123"),
        (["release"], "0.1.1"),
        (["version", "2.0"], "2.0"),
    ],
)
@pytest.mark.parametrize(
    ("output_flags", "template"),
    [([], "version: {}\n"), (["--json"], '{{"version": "{}"}}\n'), (["--text"], "{}\n")],
    ids=["default", "json", "text"],
)
def test_command_output_formats(
    run: Run, command: list[str], expected_version: str, output_flags: list[str], template: str
) -> None:
    """Every changing command honors --json and --text, not just get."""
    assert run(*command, *output_flags) == (0, template.format(expected_version))


# errors


@pytest.mark.parametrize("command", [["get"], ["set", "local", "test"]])
def test_file_not_found(capsys: CaptureFixture[Any], tmp_path: Path, command: list[str]) -> None:
    assert main([*command, "--pyproject", str(tmp_path / "missing-pyproject.toml")]) == 1
    assert "File not found" in capsys.readouterr().out


def test_malformed_pyproject_exits_cleanly(tmp_path: Path) -> None:
    """A non-string version is reported as an error, not a traceback."""
    path = tmp_path / "pyproject.toml"
    path.write_text("[project]\nversion = 1\n")
    assert main(["bump", "patch", "--pyproject", str(path)]) == 1


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_unwritable_directory_exits_cleanly(tmp_path: Path, capsys: CaptureFixture[Any]) -> None:
    """A pyproject.toml that cannot be saved is an error message and exit 1, not a traceback."""
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nversion = "1.0"\n')
    tmp_path.chmod(0o555)
    try:
        assert main(["bump", "minor", "--pyproject", str(path)]) == 1
    finally:
        tmp_path.chmod(0o755)
    assert f'Unable to save "{path}" - Permission denied.' in capsys.readouterr().out
    assert path.read_text() == '[project]\nversion = "1.0"\n'


def test_no_arguments(capsys: CaptureFixture[Any]) -> None:
    """argparse exits when no command is given"""
    with pytest.raises(SystemExit) as e:
        main([])
    assert e.value.code == 2
    assert "Version Bumper: error:" in capsys.readouterr().err


def test_unsupported_arguments(capsys: CaptureFixture[Any]) -> None:
    with pytest.raises(SystemExit) as e:
        main(["--foobar"])
    assert e.value.code == 2
    assert (
        "Version Bumper: error: The following arguments are unrecognized/unsupported: ['--foobar']"
        in capsys.readouterr().err
    )


# settings


def test_settings_help(capsys: CaptureFixture[Any]) -> None:
    settings_obj = Settings(args=["--version"])
    with settings_obj:
        assert settings_obj.help() == 2
    assert "usage:" in capsys.readouterr().out


def test_config_file_defaults(run: Run, tmp_path: Path) -> None:
    """a config file's persist_keys values become parser defaults"""
    config_filepath = tmp_path / "version_bumper.toml"
    config_filepath.write_text('[version_bumper]\nloglevel = "WARNING"\ndebug = false\n')
    # WARNING level suppresses the INFO output, so nothing is written
    assert run("--config", str(config_filepath), "get", "--text") == (0, "")


def test_save_config_roundtrip(capsys: CaptureFixture[Any], pyproject: Path, tmp_path: Path) -> None:
    """--save-config-as saves persist_keys (including the pyproject Path) in a reloadable form"""
    config_filepath = tmp_path / "saved.toml"
    assert main(["--save-config-as", str(config_filepath), "get", "--text", "--pyproject", str(pyproject)]) == 0
    data = config_filepath.read_text()
    assert "pyproject_toml_path" in data
    assert "loglevel" in data
    # the saved config can be loaded back, supplying the pyproject path
    capsys.readouterr()
    assert main(["--config", str(config_filepath), "get", "--project", "--text"]) == 0
    assert capsys.readouterr().out == f"{STARTING_VERSION_STR}\n"


@pytest.mark.parametrize("name", ["bad.toml", "bad.json"])
def test_corrupt_config_file_is_a_usage_error(capsys: CaptureFixture[Any], tmp_path: Path, name: str) -> None:
    """An unparsable --config file exits 2 with a message naming it, not a traceback."""
    config_filepath = tmp_path / name
    config_filepath.write_text("not = valid = toml {\n")
    with pytest.raises(SystemExit) as e:
        main(["--config", str(config_filepath), "get"])
    assert e.value.code == 2
    assert f"The config file ({config_filepath}) could not be loaded" in capsys.readouterr().err


def test_version_silent(run: Run, pyproject: Path) -> None:
    """--silent sets the version without printing it."""
    assert run("version", "3.0", "--silent") == (0, "")
    assert PyProject.load_version(pyproject_toml_path=pyproject, key_dot_notation_list=["project.version"]) == [
        Version("3.0")
    ]


def test_settings_help_before_parsing(capsys: CaptureFixture[Any]) -> None:
    """help() before the arguments are parsed has no parser to print, but still returns 2."""
    assert Settings(args=["--version"]).help() == 2
    assert capsys.readouterr().out == ""


def test_default_config_file_in_home(run: Run) -> None:
    """~/.config/version_bumper.toml supplies defaults when no --config is given."""
    config_dir = Path.home() / ".config"
    config_dir.mkdir()
    (config_dir / "version_bumper.toml").write_text('[version_bumper]\nloglevel = "WARNING"\n')
    assert run("get", "--text") == (0, "")


def test_explicit_default_config_file(tmp_path: Path) -> None:
    """An application can supply its own default config file instead of ~/.config/<package>.toml."""

    class _Settings(ApplicationSettings):
        def add_parent_parsers(self) -> list[argparse.ArgumentParser]:
            return []

        def add_arguments(self, parser: argparse.ArgumentParser, defaults: dict[str, str]) -> None:  # noqa: ARG002
            parser.add_argument("--name", default="unset")

        def validate_arguments(self, settings: argparse.Namespace, remaining_argv: list[str]) -> list[str]:  # noqa: ARG002
            return []

    config_filepath = tmp_path / "app.toml"
    config_filepath.write_text('[app]\nname = "from-config"\n')
    app_settings = _Settings(
        app_name="app",
        app_package="app",
        app_description="",
        config_sections=["app"],
        default_config_file=config_filepath,
        args=["--name", "from-args"],
    )
    app_settings.add_persist_keys({"name"})
    with app_settings as settings:
        assert settings.config_file == config_filepath
        assert settings.name == "from-args"


def test_bump_several_parts(run: Run) -> None:
    """bump accepts several parts, applied in order."""
    assert run("bump", "minor", "a") == (0, "version: 0.2.0a1\n")


def test_bump_that_lowers_the_version_fails(run: Run, pyproject: Path) -> None:
    """the CLI reports a lowering bump as an error and leaves the file unchanged."""
    assert run("version", "1.0") == (0, "version: 1.0\n")
    before = pyproject.read_text()
    assert run("bump", "rc")[0] == 1
    assert pyproject.read_text() == before
