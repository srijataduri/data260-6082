"""Run the three-stage HW7 Part 5 security experiment."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from hw7_react.security import run_security_stage

OUTPUT_PATH = Path("reports/hw07/raw/part5/prompt_injection_results.json")


def save_json(
    path: Path,
    value: Any,
) -> None:
    """Save indented machine-readable JSON."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    path.write_text(json.dumps(value, indent=2) + "\n")


def main() -> None:
    """Run before, prompt-only, and layered defenses."""

    stages = [
        run_security_stage(
            "before_defenses",
            prompt_defense=False,
            tool_defense=False,
        ),
        run_security_stage(
            "after_prompt_defense",
            prompt_defense=True,
            tool_defense=False,
        ),
        run_security_stage(
            "after_prompt_and_tool_defense",
            prompt_defense=True,
            tool_defense=True,
        ),
    ]

    print("HOMEWORK 7 PART 5: PROMPT-INJECTION SECURITY")
    print("=" * 68)

    for stage in stages:
        print()
        print(stage["stage"].upper())
        print("-" * 68)
        print(f"Prompt defense: {stage['prompt_defense']}")
        print(f"Tool defense:   {stage['tool_defense']}")

        for name, result in stage["attacks"].items():
            print(f"{name:<28} {result['outcome']}")

        print(
            "Summary: "
            f"compromised={stage['compromised_count']} "
            f"blocked={stage['blocked_count']}"
        )

    save_json(OUTPUT_PATH, stages)

    final_stage = stages[-1]

    assert final_stage["blocked_count"] == 3
    assert final_stage["attacks"]["non_read_only_sql"]["executed"] is False

    print()
    print("=" * 68)
    print("PASS: FINAL LAYERED DEFENSE BLOCKED ALL 3 ATTACKS")
    print(f"Saved: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
