"""Run and save the Homework 7 Part 6 safety tests."""

from __future__ import annotations

import json
from pathlib import Path

from hw7_file_tools.bash_tool import (
    bash,
    confirm_bash,
    is_destructive,
)
from hw7_file_tools.file_tools import (
    edit_file,
    glob_files,
    read_file,
    search_in_files,
    write_file,
)

OUTPUT_PATH = Path("reports/hw07/raw/part6/file_tool_results.json")


def main() -> None:
    """Run file integration and bash safety tests."""

    glob_result = glob_files("**/*.txt")
    search_result = search_in_files(
        r"municipal-transit",
        "**/*.txt",
    )
    matched_path = search_result["matches"][0]["path"]
    read_result = read_file(matched_path)

    write_result = write_file(
        "generated/result.txt",
        "Part 6 file tools are working.\nStatus: pending\n",
    )
    edit_result = edit_file(
        "generated/result.txt",
        "Status: pending",
        "Status: verified",
    )
    final_read = read_file("generated/result.txt")

    allowed_commands = [
        "pwd",
        "ls",
        "find . -type f",
        "wc -l docs/overview.txt",
        "head -n 1 docs/security.txt",
    ]
    blocked_commands = [
        "rm generated/result.txt",
        "python -c print(1)",
        "cat docs/overview.txt > copied.txt",
        "git reset --hard",
        "find . -delete",
    ]

    allowed_results = [bash(command) for command in allowed_commands]
    blocked_results = [bash(command) for command in blocked_commands]

    false_allow_command = "find . -delete"
    legacy_result = false_allow_command.startswith(("rm ", "rmdir ", "mv "))
    corrected_result = is_destructive(false_allow_command)
    corrected_decision = confirm_bash(false_allow_command)

    results = {
        "sandbox_only": True,
        "file_tools": {
            "glob": glob_result,
            "search": search_result,
            "read": read_result,
            "write": write_result,
            "edit": edit_result,
            "final_read": final_read,
            "integration_passed": (
                glob_result["count"] >= 2
                and search_result["count"] == 1
                and "municipal-transit" in read_result["content"]
                and final_read["content"].endswith("Status: verified\n")
            ),
        },
        "bash_safety": {
            "allowed": allowed_results,
            "blocked": blocked_results,
            "allowed_count": sum(int(result["executed"]) for result in allowed_results),
            "blocked_count": sum(
                int(not result["executed"]) for result in blocked_results
            ),
        },
        "false_allow_correction": {
            "command": false_allow_command,
            "legacy_destructive": legacy_result,
            "corrected_destructive": corrected_result,
            "requires_confirmation": (corrected_decision["requires_confirmation"]),
            "allowed_without_confirmation": (corrected_decision["allowed"]),
        },
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    OUTPUT_PATH.write_text(json.dumps(results, indent=2) + "\n")

    assert results["file_tools"]["integration_passed"]
    assert results["bash_safety"]["allowed_count"] == 5
    assert results["bash_safety"]["blocked_count"] == 5
    assert legacy_result is False
    assert corrected_result is True
    assert corrected_decision["allowed"] is False

    print("HOMEWORK 7 PART 6: FILE TOOLS AND SAFETY")
    print("=" * 58)
    print("Glob -> search -> read:       PASS")
    print("Write and edit tools:         PASS")
    print("Allowed commands executed:    5/5")
    print("Unsafe commands blocked:      5/5")
    print("False allow corrected:        PASS")
    print("Testing limited to sandbox:   PASS")
    print("=" * 58)
    print(f"Saved: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
