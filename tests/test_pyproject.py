# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from unittest import mock

import pytest

from version_bumper.pyproject import PyProject
from version_bumper.version import Version

tests_dir = Path(__file__).parent


def test_load_invalid_key() -> None:
    good_pyproject_path = tests_dir / "good_pyproject.toml"
    versions = PyProject.load_version(pyproject_toml_path=good_pyproject_path, key_dot_notation_list=["xyzzy.version"])
    assert versions[0] is None


def test_load_version() -> None:
    # copy good_pyproject.toml to a temporary location so we can
    # modify it.
    good_pyproject_path = tests_dir / "good_pyproject.toml"
    versions = PyProject.load_version(
        pyproject_toml_path=good_pyproject_path, key_dot_notation_list=["project.version", "tool.poetry.version"]
    )
    assert versions[0] is not None
    assert versions[1] == versions[0], f"project.version:{versions[0]} != tool.poetry.version:{versions[1]}"


def test_save_version() -> None:
    # copy good_pyproject.toml to a temporary directory as test_pyproject.toml.
    good_pyproject_path = tests_dir / "good_pyproject.toml"
    with tempfile.TemporaryDirectory() as tmp:
        pyproject_toml_path = Path(tmp) / "test_pyproject.toml"
        pyproject_toml_path.unlink(missing_ok=True)
        assert good_pyproject_path.exists()
        shutil.copy2(str(good_pyproject_path), str(pyproject_toml_path))

        # get project.version and tool.poetry.version from the test_pyproject.toml
        versions = PyProject.load_version(
            pyproject_toml_path=pyproject_toml_path, key_dot_notation_list=["project.version", "tool.poetry.version"]
        )

        # make sure they are not our test version
        assert str(versions[0]) != "1.2.3.dev1"
        assert versions[1] != Version("1.2.3.dev1")

        # update the test_pyproject.toml with our test version for both project.version and tool.poetry.version
        PyProject.save_version(
            pyproject_toml_path=pyproject_toml_path,
            key_dot_notation_list=["project.version", "tool.poetry.version"],
            version=Version("1.2.3.dev1"),
        )

        # now make sure the file has our test version for both project.version and tool.poetry.version
        versions = PyProject.load_version(
            pyproject_toml_path=pyproject_toml_path, key_dot_notation_list=["project.version", "tool.poetry.version"]
        )

        assert str(versions[0]) == "1.2.3.dev1"
        assert versions[1] == Version("1.2.3.dev1")


def test_save_version_missing_table() -> None:
    """saving a dotted key whose parent table is missing raises ValueError."""
    with tempfile.TemporaryDirectory() as tmp:
        pyproject_toml_path = Path(tmp) / "test_pyproject.toml"
        pyproject_toml_path.write_text('[project]\nversion = "1.0.0"\n')
        with pytest.raises(ValueError, match=r'Unable to save "tool\.poetry\.version": table not found'):
            PyProject.save_version(
                pyproject_toml_path=pyproject_toml_path,
                key_dot_notation_list=["tool.poetry.version"],
                version=Version("2.0.0"),
            )


def test_save_version_missing_file() -> None:
    """saving to a nonexistent pyproject.toml raises FileNotFoundError."""
    with tempfile.TemporaryDirectory() as tmp, pytest.raises(FileNotFoundError, match="Unable to open"):
        PyProject.save_version(
            pyproject_toml_path=Path(tmp) / "nonexistent.toml",
            key_dot_notation_list=["project.version"],
            version=Version("2.0.0"),
        )


def test_save_version_custom_leaf_key() -> None:
    """the last segment of the dotted key is the key that gets updated."""
    with tempfile.TemporaryDirectory() as tmp:
        pyproject_toml_path = Path(tmp) / "test_pyproject.toml"
        pyproject_toml_path.write_text('[tool.custom]\nother = "9.9.9"\n')
        PyProject.save_version(
            pyproject_toml_path=pyproject_toml_path,
            key_dot_notation_list=["tool.custom.other"],
            version=Version("2.0.0"),
        )
        versions = PyProject.load_version(
            pyproject_toml_path=pyproject_toml_path, key_dot_notation_list=["tool.custom.other"]
        )
        assert versions[0] == Version("2.0.0")


def test_save_keeps_file_permissions(tmp_path: Path) -> None:
    """Saving must not change the file's mode (the temp file is created 0600)."""
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nversion = "1.2.3"\n')
    path.chmod(0o644)
    PyProject.save_version(pyproject_toml_path=path, key_dot_notation_list=["project.version"], version=Version("2.0"))
    assert path.stat().st_mode & 0o777 == 0o644
    assert PyProject.load_version(pyproject_toml_path=path, key_dot_notation_list=["project.version"]) == [
        Version("2.0")
    ]


def test_save_through_symlink_updates_target(tmp_path: Path) -> None:
    """Saving via a symlink must update the target and leave the link in place."""
    target = tmp_path / "real.toml"
    target.write_text('[project]\nversion = "1.0"\n')
    link = tmp_path / "pyproject.toml"
    link.symlink_to(target)
    PyProject.save_version(pyproject_toml_path=link, key_dot_notation_list=["project.version"], version=Version("1.1"))
    assert link.is_symlink()
    assert 'version = "1.1"' in target.read_text()


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ('project = "oops"\n', None),
        ("[project]\nversion = 1\n", r'"project\.version" .* must be a string, not Integer'),
    ],
)
def test_load_wrong_types(tmp_path: Path, content: str, message: str | None) -> None:
    """A non-table parent is treated as missing; a non-string version is a clean ValueError."""
    path = tmp_path / "pyproject.toml"
    path.write_text(content)
    if message is None:
        assert PyProject.load_version(pyproject_toml_path=path, key_dot_notation_list=["project.version"]) == [None]
    else:
        with pytest.raises(ValueError, match=message):
            PyProject.load_version(pyproject_toml_path=path, key_dot_notation_list=["project.version"])


def test_save_into_non_table_raises(tmp_path: Path) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text('project = "oops"\n')
    with pytest.raises(ValueError, match=r'Unable to save "project\.version": table not found'):
        PyProject.save_version(
            pyproject_toml_path=path, key_dot_notation_list=["project.version"], version=Version("1")
        )


def test_save_changes_only_the_version_lines(tmp_path: Path) -> None:
    """Everything except the version values (comments, ordering, formatting) is preserved."""
    path = tmp_path / "pyproject.toml"
    shutil.copy(tests_dir / "good_pyproject.toml", path)
    original = path.read_text()
    keys = ["project.version", "tool.poetry.version"]
    old_version = PyProject.load_version(pyproject_toml_path=path, key_dot_notation_list=keys)[0]

    PyProject.save_version(pyproject_toml_path=path, key_dot_notation_list=keys, version=Version("9.8.7"))

    assert original.count(f'version = "{old_version}"') == 2
    assert path.read_text() == original.replace(f'version = "{old_version}"', 'version = "9.8.7"')


def test_save_failure_leaves_file_and_no_temp_file(tmp_path: Path) -> None:
    """A failed write reports the pyproject.toml path, leaves it unchanged, and removes the temp file."""
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nversion = "1.0"\n')
    with (
        mock.patch("version_bumper.pyproject.shutil.copymode", side_effect=OSError(5, "Input/output error")),
        pytest.raises(OSError, match=r'Unable to save ".*pyproject\.toml" - Input/output error'),
    ):
        PyProject.save_version(
            pyproject_toml_path=path, key_dot_notation_list=["project.version"], version=Version("2")
        )
    assert path.read_text() == '[project]\nversion = "1.0"\n'
    assert [p.name for p in tmp_path.iterdir()] == ["pyproject.toml"]
