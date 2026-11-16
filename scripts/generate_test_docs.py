#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2024 Roy Wright
#
# SPDX-License-Identifier: MIT

"""Generate test documentation from test docstrings.

This script extracts test information from test files and generates a markdown
table for documentation purposes.
"""

from __future__ import annotations

import ast
import re
from datetime import datetime
from pathlib import Path
from typing import NamedTuple


class TestInfo(NamedTuple):
    """Information about a test method."""

    class_name: str
    method_name: str
    docstring: str
    file_path: str


def extract_tests_from_file(file_path: Path) -> list[TestInfo]:
    """Extract test information from a Python test file.

    Args:
        file_path: Path to the test file

    Returns:
        List of TestInfo objects
    """
    tests: list[TestInfo] = []

    try:
        with open(file_path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(file_path))
    except Exception as e:  # noqa: BLE001  # pylint: disable=broad-exception-caught
        print(f"Warning: Could not parse {file_path}: {e}")
        return tests

    def add_test(class_name: str, item: ast.FunctionDef) -> None:
        docstring = ast.get_docstring(item) or "No description provided."
        # Clean up docstring - take first line only
        docstring = docstring.split("\n")[0].strip()
        tests.append(
            TestInfo(
                class_name=class_name,
                method_name=item.name,
                docstring=docstring,
                file_path=str(file_path.relative_to(Path.cwd())),
            )
        )

    module_name = file_path.stem
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            add_test(module_name, node)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name.startswith("test_"):
                    add_test(node.name, item)

    return tests


def generate_markdown_table(tests: list[TestInfo], title: str) -> str:
    """Generate a markdown table from test information.

    Args:
        tests: List of TestInfo objects
        title: Section title

    Returns:
        Markdown formatted string
    """
    if not tests:
        return ""

    lines = [f"## {title}\n"]
    lines.append("| Test Class | Test Name | Description |")
    lines.append("|------------|-----------|-------------|")

    for test in sorted(tests, key=lambda t: (t.class_name, t.method_name)):
        # Escape special markdown characters in docstrings
        description = test.docstring.replace("|", "\\|")
        # Escape underscores that start words (e.g., _get_sourcing_instructions)
        description = re.sub(r"\b_", r"\\_", description)
        lines.append(f"| {test.class_name} | `{test.method_name}` | {description} |")

    lines.append("")  # Empty line after table
    return "\n".join(lines)


def extract_table_content(content: str) -> str:
    """Extract just the table content, excluding timestamp metadata.

    Args:
        content: Full markdown content

    Returns:
        Content without timestamp lines
    """
    lines = content.split("\n")
    # Skip lines that contain timestamp
    filtered_lines = [line for line in lines if not line.startswith("> **Auto-generated**")]
    return "\n".join(filtered_lines)


def collect_tests(tests_dir: Path) -> dict[str, list[TestInfo]]:
    """Collect and extract test info from all test categories."""
    categories = {
        "Unit Tests": tests_dir,
        "Functional Tests": tests_dir / "functional",
        "Integration Tests": tests_dir / "integration",
        "E2E Tests": tests_dir / "e2e",
    }
    all_tests: dict[str, list[TestInfo]] = {}
    for category, directory in categories.items():
        tests = []
        for file_path in sorted(directory.glob("test_*.py")):
            tests.extend(extract_tests_from_file(file_path))
        all_tests[category] = tests
    return all_tests


def build_content(all_tests: dict[str, list[TestInfo]], total_count: int) -> str:
    """Build markdown content from collected test information."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    content = [
        "# Test Documentation\n",
        f"> **Auto-generated** on {timestamp}",
        f"> **Total Tests**: {total_count}\n",
        "This page provides a comprehensive overview of all tests in the project, "
        "automatically extracted from test docstrings.\n",
    ]
    for category, tests in all_tests.items():
        if tests:
            content.append(generate_markdown_table(tests, category))
    return "\n".join(content)


def write_if_changed(output_file: Path, new_content: str, total_count: int) -> None:
    """Write content to file only if the tables have changed."""
    if output_file.exists():
        existing_content = output_file.read_text(encoding="utf-8")
        if extract_table_content(existing_content) == extract_table_content(new_content):
            print(f"Test documentation unchanged: {output_file}")
            print(f"   Total tests documented: {total_count}")
            return

    output_file.write_text(new_content, encoding="utf-8")
    print(f"Generated test documentation: {output_file}")
    print(f"   Total tests documented: {total_count}")


def main() -> None:
    """Main entry point for test documentation generation."""
    project_root = Path.cwd()
    output_file = project_root / "docs" / "generated" / "tests.md"
    output_file.parent.mkdir(parents=True, exist_ok=True)

    all_tests = collect_tests(project_root / "tests")
    total_count = sum(len(tests) for tests in all_tests.values())
    new_content = build_content(all_tests, total_count)
    write_if_changed(output_file, new_content, total_count)


if __name__ == "__main__":
    main()
