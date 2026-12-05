# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

"""Tests of Version parsing, normalization, ordering, and part arithmetic."""

from __future__ import annotations

import itertools
from collections.abc import Callable
from typing import Any

import pytest
from packaging.version import Version as PackagingVersion

from version_bumper.version import Version

# (group, input, expected normal form)
NORMALIZATIONS: list[tuple[str, str, str]] = [
    ("version_roundtrip", "1", "1"),
    ("version_roundtrip", "0.1", "0.1"),
    ("version_roundtrip", "0.1.0", "0.1.0"),
    ("version_roundtrip", "2!0.1.0", "2!0.1.0"),
    ("version_roundtrip", "0.1.0a1", "0.1.0a1"),
    ("version_roundtrip", "0.1.0b1", "0.1.0b1"),
    ("version_roundtrip", "0.1.0rc1", "0.1.0rc1"),
    ("version_roundtrip", "0.1.0.post2", "0.1.0.post2"),
    ("version_roundtrip", "0.1.0a3.post2", "0.1.0a3.post2"),
    ("version_roundtrip", "0.1.0b13.post2", "0.1.0b13.post2"),
    ("version_roundtrip", "0.1.0rc123.post2", "0.1.0rc123.post2"),
    ("version_roundtrip", "0.1.0.dev3", "0.1.0.dev3"),
    ("version_roundtrip", "0.1.0.dev3+41", "0.1.0.dev3+41"),
    ("version_roundtrip", "1!0.1.0rc123.post2.dev4+41ax", "1!0.1.0rc123.post2.dev4+41ax"),
    ("normalizations", "1.2.3", "1.2.3"),
    ("normalizations", "1.2.3.a", "1.2.3a0"),
    ("normalizations", "1.2.3.a1", "1.2.3a1"),
    ("normalizations", "1.2.3.a01", "1.2.3a1"),
    ("normalizations", "1.2.3alpha1", "1.2.3a1"),
    ("normalizations", "1.2.3beta1", "1.2.3b1"),
    ("normalizations", "1.2.3c1", "1.2.3rc1"),
    ("normalizations", "1.2.3pre1", "1.2.3rc1"),
    ("normalizations", "1.2.3preview1", "1.2.3rc1"),
    ("normalizations", "1.2.3preview", "1.2.3rc0"),
    ("normalizations", "1.2.3.A", "1.2.3a0"),
    ("normalizations", "1.2.3.A1", "1.2.3a1"),
    ("normalizations", "1.2.3.A01", "1.2.3a1"),
    ("normalizations", "1.2.3Alpha1", "1.2.3a1"),
    ("normalizations", "1.2.3BETA1", "1.2.3b1"),
    ("normalizations", "1.2.3C1", "1.2.3rc1"),
    ("normalizations", "1.2.3PRE1", "1.2.3rc1"),
    ("normalizations", "1.2.3Preview1", "1.2.3rc1"),
    ("normalizations", "1.2.3PREVIEW", "1.2.3rc0"),
    ("prerelease_separators", "1.1a", "1.1a0"),
    ("prerelease_separators", "1.1.a", "1.1a0"),
    ("prerelease_separators", "1.1-a", "1.1a0"),
    ("prerelease_separators", "1.1_a", "1.1a0"),
    ("prerelease_separators", "1.1a.2", "1.1a2"),
    ("prerelease_separators", "1.1a-2", "1.1a2"),
    ("prerelease_separators", "1.1a_2", "1.1a2"),
    ("postrelease_separators", "1.2.3.post1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3.post.1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3.post-1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3.post_1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3-post1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3-post.1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3-post-1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3-post_1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3_post1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3_post.1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3_post-1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3_post_1", "1.2.3.post1"),
    ("postrelease_separators", "1.2.3.post", "1.2.3.post0"),
    ("postrelease_separators", "1.2.3-post", "1.2.3.post0"),
    ("postrelease_separators", "1.2.3_post", "1.2.3.post0"),
    ("postrelease_separators", "1.2.3-1", "1.2.3.post1"),
    ("dev_separators", "1.2.3.dev1", "1.2.3.dev1"),
    ("dev_separators", "1.2.3-dev1", "1.2.3.dev1"),
    ("dev_separators", "1.2.3_dev1", "1.2.3.dev1"),
    ("dev_separators", "1.2.3dev1", "1.2.3.dev1"),
    ("dev_separators", "1.2.3.dev.1", "1.2.3.dev1"),
    ("dev_separators", "1.2.3-dev-1", "1.2.3.dev1"),
    ("dev_separators", "1.2.3_dev_1", "1.2.3.dev1"),
    ("dev_separators", "1.2.3dev", "1.2.3.dev0"),
    ("whitespaces", " 1.2.3", "1.2.3"),
    ("whitespaces", "\t1.2.3.a", "1.2.3a0"),
    ("whitespaces", "\n1.2.3.a1", "1.2.3a1"),
    ("whitespaces", "\r1.2.3.a01", "1.2.3a1"),
    ("whitespaces", "\x0c1.2.3alpha1", "1.2.3a1"),
    ("whitespaces", "\x0b1.2.3beta1", "1.2.3b1"),
    ("whitespaces", "1.2.3c1 ", "1.2.3rc1"),
    ("whitespaces", "1.2.3pre1\t", "1.2.3rc1"),
    ("whitespaces", "1.2.3preview1\n", "1.2.3rc1"),
    ("whitespaces", "1.2.3preview\r", "1.2.3rc0"),
    ("whitespaces", "1.2.3preview1\x0c", "1.2.3rc1"),
    ("whitespaces", "1.2.3preview1\x0b", "1.2.3rc1"),
    ("whitespaces", " \t\n\r\x0c\x0b1.2.3preview1 \t\n\r\x0c\x0b", "1.2.3rc1"),
    ("v_prefix", "v1.2.3.dev1", "1.2.3.dev1"),
    ("v_prefix", "V1.1", "1.1"),
    ("local", "v1.2.3+foo", "1.2.3+foo"),
    ("local", "v1.2.3+foo0100", "1.2.3+foo0100"),
    ("local", "v1.2.3+ubuntu.1", "1.2.3+ubuntu.1"),
    ("local", "v1.2.3+ubuntu-1", "1.2.3+ubuntu.1"),
    ("local", "v1.2.3+ubuntu_1", "1.2.3+ubuntu.1"),
    ("major_minor_post", "0.9", "0.9"),
    ("major_minor_post", "1.0.dev1", "1.0.dev1"),
    ("major_minor_post", "1.0.dev2", "1.0.dev2"),
    ("major_minor_post", "1.0.dev3", "1.0.dev3"),
    ("major_minor_post", "1.0.dev4", "1.0.dev4"),
    ("major_minor_post", "1.0c1", "1.0rc1"),
    ("major_minor_post", "1.0c2", "1.0rc2"),
    ("major_minor_post", "1.0", "1.0"),
    ("major_minor_post", "1.0.post1", "1.0.post1"),
    ("major_minor_post", "1.1.dev1", "1.1.dev1"),
    ("date_versions", "2012.1", "2012.1"),
    ("date_versions", "2012.2", "2012.2"),
    ("date_versions", "2012.3", "2012.3"),
    ("date_versions", "2012.15", "2012.15"),
    ("date_versions", "2013.1", "2013.1"),
    ("date_versions", "2013.2", "2013.2"),
    ("possible_combinations", "1.dev0", "1.dev0"),
    ("possible_combinations", "1.0.dev456", "1.0.dev456"),
    ("possible_combinations", "1.0a1", "1.0a1"),
    ("possible_combinations", "1.0a2.dev456", "1.0a2.dev456"),
    ("possible_combinations", "1.0a12.dev456", "1.0a12.dev456"),
    ("possible_combinations", "1.0a12", "1.0a12"),
    ("possible_combinations", "1.0b1.dev456", "1.0b1.dev456"),
    ("possible_combinations", "1.0b2", "1.0b2"),
    ("possible_combinations", "1.0b2.post345.dev456", "1.0b2.post345.dev456"),
    ("possible_combinations", "1.0b2.post345", "1.0b2.post345"),
    ("possible_combinations", "1.0rc1.dev456", "1.0rc1.dev456"),
    ("possible_combinations", "1.0rc1", "1.0rc1"),
    ("possible_combinations", "1.0", "1.0"),
    ("possible_combinations", "1.0+abc.5", "1.0+abc.5"),
    ("possible_combinations", "1.0+abc.7", "1.0+abc.7"),
    ("possible_combinations", "1.0+5", "1.0+5"),
    ("possible_combinations", "1.0.post456.dev34", "1.0.post456.dev34"),
    ("possible_combinations", "1.0.post456", "1.0.post456"),
    ("possible_combinations", "1.0.15", "1.0.15"),
    ("possible_combinations", "1.1.dev1", "1.1.dev1"),
    ("major_minor", "1.1.0", "1.1.0"),
    ("major_minor", "1.1a1", "1.1a1"),
]


@pytest.mark.parametrize(
    ("version_str", "expected"),
    [pytest.param(s, e, id=f"{group}-{i}") for i, (group, s, e) in enumerate(NORMALIZATIONS)],
)
def test_normalization(version_str: str, expected: str) -> None:
    assert str(Version(version_str)) == expected


# (smaller, larger)
ORDERED_PAIRS: list[tuple[str, str]] = [
    ("1", "2"),
    ("0.1", "0.1.1"),
    ("0.1.1", "0.1.11"),
    ("0.1.0", "1!0.1.0"),
    ("2!0.1.0", "2!0.1.1"),
    ("2!0.1.0", "3!0.1.0"),
    ("0.1.0a1", "0.1.0a2"),
    ("0.1.0a1", "0.1.0b1"),
    ("0.1.0rc1", "0.1.1rc1"),
    ("0.1.0.post2", "0.1.0.post3"),
    ("0.1.0a3.post2", "0.1.0a4.post2"),
    ("0.1.0b13.post2", "0.1.0b13.post4"),
    ("0.1.0rc123.post2", "0.1.1rc123.post2"),
    ("0.1.0rc123.post2", "0.2.0rc123.post2"),
    ("0.1.0rc123.post2", "1.1.0rc123.post2"),
    ("0.1.0.dev3", "0.1.1.dev3"),
    ("0.1.0.dev3", "0.1.0.dev4"),
    ("0.1.0.dev3+40", "0.1.0.dev3+41"),
    ("1!0.1.0rc123.post2.dev4+41ax", "1!0.1.0rc123.post2.dev4+41bx"),
    ("1.0a1", "1.0"),
    ("1.0a2", "1.0a10"),
    ("1.0a1.dev1", "1.0a1"),
    ("1.0.dev1", "1.0"),
    ("1.0.dev1", "1.0a1"),
    ("1.0.dev1", "1.0.post1"),
    ("1.0+2", "1.0+10"),
    ("1.0rc1", "1.0.post1"),
]


@pytest.mark.parametrize(("smaller", "larger"), ORDERED_PAIRS)
def test_ordering(smaller: str, larger: str) -> None:
    """Ordering is strict in both directions and conforms to PEP 440."""
    assert Version(smaller) < Version(larger)
    assert not Version(larger) < Version(smaller)
    assert Version(smaller) != Version(larger)


@pytest.mark.parametrize(
    "version_str",
    [
        "1",
        "0.1",
        "0.1.1",
        "2!0.1.0",
        "0.1.0a1",
        "0.1.0b1",
        "0.1.0rc1",
        "0.1.0.post2",
        "0.1.0a3.post2",
        "0.1.0rc123.post2",
        "0.1.0.dev3",
        "0.1.0.dev3+41",
        "1!0.1.0rc123.post2.dev4+41ax",
    ],
)
def test_equal(version_str: str) -> None:
    assert Version(version_str) == Version(version_str)
    assert hash(Version(version_str)) == hash(Version(version_str))


# (start, part, expected)
BUMPS: list[tuple[str, str, str]] = [
    ("1", "local", "1+1"),
    ("1.2.3+40", "local", "1.2.3+41"),
    ("1.2.3+foo19", "local", "1.2.3+foo20"),
    ("1.2.3+foo0109", "local", "1.2.3+foo0110"),
    ("1.2.3+foo99", "local", "1.2.3+foo100"),
    ("1.2.3+ubuntu.9", "local", "1.2.3+ubuntu.10"),
    ("1", "epoch", "1!1"),
    ("1!1", "epoch", "2!1"),
    ("1", "major", "2"),
    ("1", "minor", "1.1"),
    ("1", "patch", "1.0.1"),
    ("1", "a", "1a1"),
    ("1a1", "a", "1a2"),
    ("1", "b", "1b1"),
    ("1", "rc", "1rc1"),
    ("1rc1", "rc", "1rc2"),
    ("1", "post", "1.post1"),
    ("1.post1", "post", "1.post2"),
    ("1", "dev", "1.dev1"),
    ("1.dev1", "dev", "1.dev2"),
    ("1.2.3", "rc", "1.2.3rc1"),
    ("1.1.1", "patch", "1.1.2"),
    ("1.1.2", "minor", "1.2.0"),
    ("0.9", "major", "1.0"),
    ("1.0", "a", "1.0a1"),
    ("1.0a1", "a", "1.0a2"),
    ("1.0a2", "b", "1.0b1"),
    ("1.01", "rc", "1.1rc1"),
]


@pytest.mark.parametrize(("start", "part", "expected"), BUMPS)
def test_bump(start: str, part: str, expected: str) -> None:
    assert str(Version(start).bump(part=part)) == expected


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        ("1.0.rc1", "1.0"),
        ("1.0.rc1.dev1", "1.0"),
        ("1.0.rc1.post2", "1.0"),
        ("1.0.rc1+foo3", "1.0"),
        ("1.0.rc1.post3.dev4+foo5", "1.0"),
    ],
)
def test_bump_release(start: str, expected: str) -> None:
    assert str(Version(start).bump_release()) == expected


# (start, set() keyword arguments, expected)
SETS: list[tuple[str, dict[str, Any], str]] = [
    ("1.2", {"part": "epoch", "value": "2"}, "2!1.2"),
    ("1.2", {"part": "major", "value": "2"}, "2.2"),
    ("1.2", {"part": "major", "value": "2", "clear_right": True}, "2.0"),
    ("1.2", {"part": "minor", "value": "5"}, "1.5"),
    ("1.2.3-rc2", {"part": "minor", "value": "5"}, "1.5.3rc2"),
    ("1.2-rc2", {"part": "minor", "value": "5"}, "1.5rc2"),
    ("1.2-rc2", {"part": "minor", "value": "5", "clear_right": False}, "1.5rc2"),
    ("1.2-rc2", {"part": "minor", "value": "5", "clear_right": True}, "1.5"),
    ("1.2", {"part": "major", "value": "2"}, "2.2"),
    ("1.2", {"part": "local", "value": "foo0100"}, "1.2+foo0100"),
    ("1.2", {"part": "dev", "value": "dev"}, "1.2.dev0"),
    ("1.2", {"part": "dev", "value": ""}, "1.2"),
    ("1.2", {"part": "rc", "value": ""}, "1.2rc0"),
]


@pytest.mark.parametrize(("start", "kwargs", "expected"), SETS)
def test_set(start: str, kwargs: dict[str, Any], expected: str) -> None:
    assert str(Version(start).set(**kwargs)) == expected


def test_missing_minor_ordering() -> None:
    """A release without a minor part sorts before the same release with one."""
    assert Version("1") == Version("1")
    assert not Version("1") < Version("1")
    for longer in ("1.0", "1.1"):
        assert Version("1") < Version(longer)
        assert not Version(longer) < Version("1")
        assert Version("1") != Version(longer)


@pytest.mark.parametrize("version_str", ["1.2.3.", "vv1.0"], ids=["trailing-dot", "double-v"])
def test_invalid_version(version_str: str) -> None:
    with pytest.raises(ValueError, match="Invalid version string"):
        Version(version_str)


def test_major_minor() -> None:
    for version_value in range(1, 12):
        version_str = f"0.{version_value}"
        assert str(Version(version_str)) == version_str
        assert str(Version(version_str).bump(part="minor")) == f"0.{version_value + 1}"


def test_release_width_equality() -> None:
    """versions differing only in release segment count are distinct but ordered"""
    assert Version("1") != Version("1.0")
    assert Version("1") < Version("1.0")
    assert not Version("1.0") < Version("1")
    assert Version("1.0") != Version("1.0.0")
    assert Version("1.0") < Version("1.0.0")


def test_equality_with_non_version() -> None:
    assert Version("1.0") != "1.0"
    assert Version("1.0") != 1.0
    with pytest.raises(TypeError):
        Version("1.0") < "1.0"  # noqa: B015


def test_hashable() -> None:
    assert hash(Version("1.0")) == hash(Version("1.0"))
    assert len({Version("1.0"), Version("1.0"), Version("1.0.0")}) == 2


def test_extra_release_segments() -> None:
    """release segments beyond patch are preserved, not silently dropped"""
    assert str(Version("1.2.3.4")) == "1.2.3.4"
    assert str(Version("1.2.3.4.5")) == "1.2.3.4.5"
    assert Version("1.2.3") < Version("1.2.3.4")
    # extra segments are to the right of patch, so they clear on patch/minor/major bump
    assert str(Version("1.2.3.4").bump(part="patch")) == "1.2.4.0"
    assert str(Version("1.2.3.4").bump(part="minor")) == "1.3.0.0"
    assert str(Version("1.2.3.4").bump(part="major")) == "2.0.0.0"
    # but are preserved when bumping parts to their right
    assert str(Version("1.2.3.4").bump(part="dev")) == "1.2.3.4.dev1"
    assert str(Version("1.2.3.4.dev1").bump_release()) == "1.2.3.4"


def test_invalid_part_bump() -> None:
    version = Version("1.2.3")
    assert str(version.bump(part="minor")) == "1.3.0"
    with pytest.raises(ValueError, match="Invalid part value"):
        version.bump(part="foobar")


def test_set_invalid_part() -> None:
    ver = Version("1.2.3")
    ver.set(part="foo", value="4")  # can't set unsupported part
    assert str(ver) == "1.2.3"


@pytest.mark.parametrize("value", ["", "x", "-1", "1.5"])
def test_set_integer_part_rejects_non_integer(value: str) -> None:
    with pytest.raises(ValueError, match=r"The major part must be a non-negative integer"):
        Version("1.2").set(part="major", value=value)


# Differential test: normalization must match the reference implementation (packaging) on every
# combination of epoch, release, pre, post, dev, and local spellings and separators.
_EPOCHS = ("", "1!", "10!")
_RELEASES = ("0", "1", "1.0", "1.2.3", "1.2.3.4", "01.02", "2012.15")
_PRES = ("", "a", "a1", "b2", "rc0", "c3", "alpha4", "beta5", "pre6", "preview7", ".a1", "-rc.2", "_b_3", "RC1")
_POSTS = ("", ".post1", ".post", "-1", "post2", "-post.3", ".r4", ".rev5")
_DEVS = ("", ".dev", "dev1", ".dev2", "-dev_3")
_LOCALS = ("", "+abc", "+abc.5", "+ubuntu-1", "+A_b.0")


def _normalized(parse: Callable[[str], object], version_str: str) -> str | None:
    """str() of the parsed version, or None if the parser rejects it."""
    try:
        return str(parse(version_str))
    except ValueError:  # packaging's InvalidVersion is a ValueError
        return None


def test_normalization_matches_packaging() -> None:
    combinations = ("".join(parts) for parts in itertools.product(_EPOCHS, _RELEASES, _PRES, _POSTS, _DEVS, _LOCALS))
    mismatches = [
        (s, expected, actual)
        for s in combinations
        if (expected := _normalized(PackagingVersion, s)) != (actual := _normalized(Version, s))
    ]
    assert mismatches == []
