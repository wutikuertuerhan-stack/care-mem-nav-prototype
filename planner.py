"""Rule-based stand-in for a frozen VLM/VLA high-level planner."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Subgoal:
    """Symbolic subgoal produced by the toy high-level planner."""

    target_floor: int
    rationale: str


class RuleBasedHighLevelPlanner:
    """Tiny instruction parser used instead of a real frozen VLM/VLA model."""

    FLOOR_RULES: dict[str, int] = {
        "first floor": 1,
        "floor 1": 1,
        "second floor": 2,
        "floor 2": 2,
        "third floor": 3,
        "floor 3": 3,
    }

    def plan(self, instruction: str) -> Subgoal:
        lowered = instruction.lower()
        for phrase, floor in self.FLOOR_RULES.items():
            if phrase in lowered:
                return Subgoal(
                    target_floor=floor,
                    rationale=(
                        "Rule matched a floor-level navigation instruction; "
                        "no neural planner is used in this toy prototype."
                    ),
                )
        raise ValueError(f"Unsupported instruction for toy planner: {instruction!r}")
