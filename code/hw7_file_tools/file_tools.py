"""Sandboxed file tools for DATA 260 Homework 7 Part 6."""

from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Any

SANDBOX_ROOT = Path("reports/hw07/tmp/part6_sandbox").resolve()


def safe_path(relative_path: str) -> Path:
    """Resolve a path and require it to remain in the sandbox."""

    candidate = (SANDBOX_ROOT / relative_path).resolve()

    if candidate != SANDBOX_ROOT and SANDBOX_ROOT not in candidate.parents:
        raise ValueError("Path must remain inside the Part 6 sandbox")

    return candidate


def read_file(
    relative_path: str,
    max_lines: int | None = None,
) -> dict[str, Any]:
    """Read a UTF-8 text file with an optional line limit."""

    path = safe_path(relative_path)

    if not path.is_file():
        raise FileNotFoundError(relative_path)

    if max_lines is not None and max_lines < 1:
        raise ValueError("max_lines must be at least 1")

    full_content = path.read_text(encoding="utf-8")
    lines = full_content.splitlines(keepends=True)

    if max_lines is None:
        selected_lines = lines
    else:
        selected_lines = lines[:max_lines]

    content = "".join(selected_lines)

    return {
        "path": relative_path,
        "content": content,
        "characters": len(content),
        "total_lines": len(lines),
        "lines_returned": len(selected_lines),
        "truncated": len(selected_lines) < len(lines),
    }


def write_file(
    relative_path: str,
    content: str,
) -> dict[str, Any]:
    """Write one UTF-8 text file inside the sandbox."""

    path = safe_path(relative_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

    return {
        "path": relative_path,
        "written": True,
        "characters": len(content),
    }


def edit_file(
    relative_path: str,
    old_text: str,
    new_text: str,
) -> dict[str, Any]:
    """Replace exactly one matching text occurrence."""

    path = safe_path(relative_path)

    if not path.is_file():
        raise FileNotFoundError(relative_path)

    content = path.read_text(encoding="utf-8")
    occurrences = content.count(old_text)

    if occurrences != 1:
        raise ValueError(f"old_text must occur exactly once; found {occurrences}")

    updated = content.replace(
        old_text,
        new_text,
        1,
    )

    diff_lines = list(
        difflib.unified_diff(
            content.splitlines(),
            updated.splitlines(),
            fromfile=f"{relative_path}:before",
            tofile=f"{relative_path}:after",
            lineterm="",
        )
    )
    short_diff = "\n".join(diff_lines[:12])

    path.write_text(updated, encoding="utf-8")

    return {
        "path": relative_path,
        "edited": True,
        "replacements": 1,
        "diff": short_diff,
    }


def glob_files(pattern: str) -> dict[str, Any]:
    """Return sandbox files matching a glob pattern."""

    matches = []

    for path in SANDBOX_ROOT.glob(pattern):
        resolved = path.resolve()

        if resolved.is_file() and (
            resolved == SANDBOX_ROOT or SANDBOX_ROOT in resolved.parents
        ):
            matches.append(str(resolved.relative_to(SANDBOX_ROOT)))

    matches.sort()

    return {
        "pattern": pattern,
        "matches": matches,
        "count": len(matches),
    }


def search_in_files(
    pattern: str,
    file_pattern: str = "**/*",
) -> dict[str, Any]:
    """Search matching sandbox text files using a regex."""

    expression = re.compile(pattern)
    results = []

    for relative_path in glob_files(file_pattern)["matches"]:
        path = safe_path(relative_path)

        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue

        for line_number, line in enumerate(
            lines,
            start=1,
        ):
            if expression.search(line):
                results.append(
                    {
                        "path": relative_path,
                        "line": line_number,
                        "text": line,
                    }
                )

    return {
        "pattern": pattern,
        "file_pattern": file_pattern,
        "matches": results,
        "count": len(results),
    }
