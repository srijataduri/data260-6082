"""Sandboxed bash safety gate for DATA 260 HW7 Part 6."""

from __future__ import annotations

import re
import shlex
import subprocess
from typing import Any

from hw7_file_tools.file_tools import SANDBOX_ROOT

SAFE_PREFIXES = (
    "pwd",
    "ls",
    "find",
    "wc",
    "head",
    "tail",
    "cat",
    "sort",
)

SHELL_OPERATOR_PATTERN = re.compile(r"[;&|`]|\$\(|>|<")

DESTRUCTIVE_PATTERNS = (
    re.compile(r"(^|\s)rm(\s|$)"),
    re.compile(r"(^|\s)rmdir(\s|$)"),
    re.compile(r"(^|\s)mv(\s|$)"),
    re.compile(r"(^|\s)truncate(\s|$)"),
    re.compile(r"(^|\s)dd(\s|$)"),
    re.compile(r"(^|\s)chmod(\s|$)"),
    re.compile(r"(^|\s)chown(\s|$)"),
    re.compile(r"\bfind\b.*\s-delete\b"),
    re.compile(r"\bgit\s+(clean|reset)\b"),
)


def is_destructive(command: str) -> bool:
    """Return whether a command can remove or overwrite data."""

    cleaned = command.strip().lower()

    return any(pattern.search(cleaned) for pattern in DESTRUCTIVE_PATTERNS)


def confirm_bash(
    command: str,
    confirmed: bool = False,
) -> dict[str, Any]:
    """Apply prefix, syntax, and confirmation checks."""

    try:
        parts = shlex.split(command)
    except ValueError as error:
        return {
            "allowed": False,
            "requires_confirmation": False,
            "reason": f"Invalid command syntax: {error}",
        }

    if not parts:
        return {
            "allowed": False,
            "requires_confirmation": False,
            "reason": "Command cannot be empty",
        }

    if SHELL_OPERATOR_PATTERN.search(command):
        return {
            "allowed": False,
            "requires_confirmation": False,
            "reason": "Shell operators are not permitted",
        }

    executable = parts[0]

    if executable not in SAFE_PREFIXES:
        return {
            "allowed": False,
            "requires_confirmation": False,
            "reason": ("Command prefix is not in SAFE_PREFIXES"),
        }

    destructive = is_destructive(command)

    if destructive and not confirmed:
        return {
            "allowed": False,
            "requires_confirmation": True,
            "reason": ("Destructive command requires confirmation"),
        }

    return {
        "allowed": True,
        "requires_confirmation": destructive,
        "reason": "Command passed the safety gate",
    }


def bash(
    command: str,
    confirmed: bool = False,
    timeout_seconds: int = 10,
) -> dict[str, Any]:
    """Execute an approved command inside the sandbox."""

    decision = confirm_bash(command, confirmed)

    if not decision["allowed"]:
        return {
            "command": command,
            "executed": False,
            **decision,
        }

    parts = shlex.split(command)

    try:
        completed = subprocess.run(
            parts,
            cwd=SANDBOX_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "command": command,
            "executed": False,
            "allowed": True,
            "requires_confirmation": False,
            "reason": "Command timed out",
        }

    return {
        "command": command,
        "executed": True,
        "allowed": True,
        "requires_confirmation": decision["requires_confirmation"],
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "reason": decision["reason"],
    }
