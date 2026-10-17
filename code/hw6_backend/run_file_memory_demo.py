"""Generate HW6 Part 4 file-memory evidence."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from hw6_backend.file_memory import (
    consolidation_status,
    load_memory,
    memory_line_count,
    read_last_consolidation_time,
)
from hw6_backend.file_memory_commands import (
    handle_memory_command,
)


ROOT = Path(__file__).resolve().parents[2]
MEMORY_PATH = ROOT / "MEMORY.md"
RAW_PATH = ROOT / "reports" / "hw06" / "raw"


def save_json(
    filename: str,
    value: dict,
) -> None:
    """Save one JSON evidence file."""

    path = RAW_PATH / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            value,
            indent=2,
            ensure_ascii=False,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def main() -> None:
    """Run the file-memory demonstration."""

    original = load_memory(MEMORY_PATH)
    original_count = memory_line_count(
        MEMORY_PATH
    )

    with TemporaryDirectory() as directory:
        memory_copy = (
            Path(directory) / "MEMORY.md"
        )

        memory_copy.write_text(
            original + "\n",
            encoding="utf-8",
        )

        help_result = handle_memory_command(
            "/help",
            path=memory_copy,
        )

        memory_result = handle_memory_command(
            "/memory",
            path=memory_copy,
        )

        dream_result = handle_memory_command(
            (
                "/dream Remember that I prefer "
                "elevator outage alerts."
            ),
            path=memory_copy,
        )

        with memory_copy.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                "- The preferred weekday commute "
                "route is Route 22.\n"
            )
            file.write(
                "- Route 23 is the backup route "
                "when Route 22 is unavailable.\n"
            )

        before_count = memory_line_count(
            memory_copy
        )

        compact_result = handle_memory_command(
            "/compact",
            path=memory_copy,
        )

        after_count = memory_line_count(
            memory_copy
        )

        last_time = read_last_consolidation_time(
            memory_copy
        )

        assert last_time is not None

        time_test = consolidation_status(
            memory_copy,
            now=last_time + timedelta(hours=25),
        )

        threshold_copy = (
            Path(directory) / "THRESHOLD.md"
        )

        threshold_text = original.rstrip()

        for number in range(1, 27):
            threshold_text += (
                "\n- Temporary threshold fact "
                f"{number}."
            )

        threshold_copy.write_text(
            threshold_text + "\n",
            encoding="utf-8",
        )

        line_test = consolidation_status(
            threshold_copy
        )

        command_results = {
            "/help": help_result,
            "/memory": memory_result,
            "/dream": dream_result,
            "/compact": compact_result,
        }

        consolidation_results = {
            "isolated_copy_used": True,
            "real_memory_count": original_count,
            "before_count": before_count,
            "after_count": after_count,
            "removed_count": (
                before_count - after_count
            ),
            "more_than_40_lines": line_test,
            "more_than_24_hours": time_test,
        }

        save_json(
            "part4_memory_command_results.json",
            {
                "student": "Srija Taduri",
                "commands": command_results,
            },
        )

        save_json(
            "part4_consolidation_results.json",
            consolidation_results,
        )

        assert len(
            help_result["data"]["commands"]
        ) == 4
        assert dream_result["data"][
            "added_count"
        ] == 1
        assert before_count == 18
        assert after_count == 16
        assert line_test["too_many_lines"]
        assert time_test["older_than_24_hours"]

    assert load_memory(MEMORY_PATH) == original

    print("===== HW6 PART 4 FILE MEMORY =====")
    print("Commands verified: 4")
    print("Dream facts added: 1")
    print(
        "Consolidation counts:",
        before_count,
        "->",
        after_count,
    )
    print(
        "More than 40 lines:",
        line_test["needed"],
    )
    print(
        "More than 24 hours:",
        time_test["needed"],
    )
    print("Real MEMORY.md unchanged: True")
    print("PASS: Four memory commands verified.")
    print("PASS: Both consolidation rules verified.")
    print("PASS: Part 4 evidence files saved.")


if __name__ == "__main__":
    main()