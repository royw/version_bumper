# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import argparse
import json
from pathlib import Path

from loguru import logger

from version_bumper.pyproject import PyProject
from version_bumper.version import Version


def version_command(settings: argparse.Namespace) -> None:
    """
    Set the version in the pyproject.toml file.
    """
    version = Version(settings.value)
    __save_version(pyproject_toml_path=settings.pyproject_toml_path, version=version)
    if not settings.silent:
        __output(settings=settings, versions={"version": str(version)})


def get_command(settings: argparse.Namespace) -> None:
    """
    Get the version (project.version, or tool.poetry.version, or both) from the pyproject.toml file.
    """
    keys = __requested_keys(settings)
    versions = __found_versions(pyproject_toml_path=settings.pyproject_toml_path, keys=keys)
    if not versions:
        errmsg = f'No version found in "{settings.pyproject_toml_path}" (looked for {", ".join(keys)})'
        raise ValueError(errmsg)
    __output(settings=settings, versions=versions)


def __requested_keys(settings: argparse.Namespace) -> list[str]:
    """
    The version keys the get command was asked for (--project and/or --poetry).
    """
    wanted = {"project.version": settings.project, "tool.poetry.version": settings.poetry}
    return [key for key, is_wanted in wanted.items() if is_wanted]


def __found_versions(pyproject_toml_path: Path, keys: list[str]) -> dict[str, str]:
    """
    Load the given version keys, warning about each one that is missing.
    Returns the found versions as {key: version string}.
    """
    version_list = PyProject.load_version(pyproject_toml_path=pyproject_toml_path, key_dot_notation_list=keys)
    found: dict[str, str] = {}
    for key, version in zip(keys, version_list, strict=True):
        if version is None:
            logger.warning(f'"{key}" not found in "{pyproject_toml_path}"')
        else:
            found[key] = str(version)
    return found


def bump_command(settings: argparse.Namespace) -> None:
    """
    A version consists of several parts: epoch, major, minor, patch, release, a, b, rc, post, dev, and local.
    This method increments the given parts, in order (ex: ["minor", "a"]: 1.0b2 -> 1.1 -> 1.1a1).

    raises: ValueError if the result would lower the public version (ex: bumping "a" on 1.0b2 gives
    1.0a1), as that is almost always a mistake.  The local label (+...) is build metadata that is not
    part of release ordering, so a bump that only changes it is allowed.  The version command can set
    any version.
    """
    original: Version = __load_version_or_raise(settings=settings)
    version = __bumped(original, settings.parts)
    if __public(version) < __public(original):
        raise ValueError(__lowered_message(original=original, bumped=version, parts=settings.parts))
    __save_version(pyproject_toml_path=settings.pyproject_toml_path, version=version)
    __output(settings=settings, versions={"version": str(version)})


def __bumped(version: Version, parts: list[str]) -> Version:
    """
    A copy of the version with each part bumped in turn.
    """
    bumped = Version(str(version))
    for part in parts:
        bumped.bump(part=part)
    return bumped


def __public(version: Version) -> Version:
    """
    A copy of the version without its local label.
    """
    public = Version(str(version))
    public.local = ""
    return public


def __lowered_message(original: Version, bumped: Version, parts: list[str]) -> str:
    """
    Explain why the bump was refused and how to get a higher (or an exact) version.
    """
    suggested = __bumped(original, ["minor", *parts])
    return (
        f"{original} -> {bumped} would lower the version. "
        f'Also bump a release part, ex: "bump minor {" ".join(parts)}" -> {suggested}, '
        f'or set the version exactly with: "version {bumped}"'
    )


def release_command(settings: argparse.Namespace) -> None:
    """
    A release version consists of several parts: epoch, major, minor, and patch.
    This method removes the remaining parts: a, b, rc, post, dev, and local.
    """
    version: Version = __load_version_or_raise(settings)
    version.bump_release()
    __save_version(pyproject_toml_path=settings.pyproject_toml_path, version=version)
    __output(settings=settings, versions={"version": str(version)})


def set_command(settings: argparse.Namespace) -> None:
    """
    A version consists of several parts: epoch, major, minor, patch, release, a, b, rc, post, dev, and local.
    This method allows setting any of the individual parts.
    """
    version: Version = __load_version_or_raise(settings)
    version.set(part=settings.part, value=settings.value, clear_right=settings.clear_right)
    __save_version(pyproject_toml_path=settings.pyproject_toml_path, version=version)
    __output(settings=settings, versions={"version": str(version)})


def __save_version(pyproject_toml_path: Path, version: Version) -> None:
    """
    Saves the version to the pyproject.toml file.  Always overwrites the project.version.
    If the pyproject.toml file already has a tool.poetry.version, it will be overwritten,
    but will not be created.
    """
    # if tool.poetry.version exists, then overwrite it
    versions: list[Version | None] = PyProject.load_version(
        pyproject_toml_path=pyproject_toml_path, key_dot_notation_list=["tool.poetry.version"]
    )

    keys = ["project.version"]
    if versions[0] is not None:
        # only update tool.poetry.version, i.e. DO NOT CREATE
        keys.append("tool.poetry.version")

    # always save to project.version
    PyProject.save_version(pyproject_toml_path=pyproject_toml_path, key_dot_notation_list=keys, version=version)


def __sanity_check_loaded_versions(project_version: Version | None, poetry_version: Version | None) -> Version | None:
    """
    A pyproject.toml file must contain project.version and optionally tool.poetry.version.
    This method returns the project version and will raise ValueError if tool.poetry.version exists and doesn't
    match the project.version.
    """
    if poetry_version is not None and project_version != poetry_version:
        errmsg = f"project.version {project_version!s} does not match tool.poetry.version {poetry_version!s}"
        raise ValueError(errmsg)
    return project_version


def __load_version(settings: argparse.Namespace) -> Version | None:
    """
    Loads the version from the pyproject.toml file.
    """
    # try to load both project.version and tool.poetry.version
    versions: list[Version | None] = PyProject.load_version(
        pyproject_toml_path=settings.pyproject_toml_path,
        key_dot_notation_list=["project.version", "tool.poetry.version"],
    )
    # sanity check what we loaded
    return __sanity_check_loaded_versions(versions[0], versions[1])


def __load_version_or_raise(settings: argparse.Namespace) -> Version:
    """
    Loads the version from the pyproject.toml file, raising ValueError if no version is found.
    """
    version = __load_version(settings)
    if version is None:
        errmsg = (
            f"Unable to extract neither project.version nor tool.poetry.version  from {settings.pyproject_toml_path}"
        )
        raise ValueError(errmsg)
    return version


def __output(settings: argparse.Namespace, versions: dict[str, str]) -> None:
    """
    Formats and outputs the version(s) to the logger.  The supported formats are:
    --json, --text, and default, where default is human-readable meant for the console.
    """
    if settings.json:
        logger.info(json.dumps(versions))
    elif settings.text:
        logger.info("\n".join([str(versions[key]) for key in versions]))
    else:
        for key, value in versions.items():
            logger.info(f"{key}: {value}")
