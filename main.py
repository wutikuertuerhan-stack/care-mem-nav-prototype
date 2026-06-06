"""Run the CARE-Mem toy navigation demo.

Usage:
    python main.py
"""

from __future__ import annotations

from pathlib import Path

from care_mem import CareMemUpdater
from environment import MallEnvironment
from memory import MapMemory
from navigator import ClassicalNavigator, ExecutionMonitor
from planner import RuleBasedHighLevelPlanner


class DemoLogger:
    """Print logs and save the same transcript to disk."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def log(self, message: str = "") -> None:
        self.lines.append(message)
        print(message)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def run_demo() -> list[str]:
    logger = DemoLogger()

    environment = MallEnvironment()
    memory = MapMemory.from_environment(environment)
    planner = RuleBasedHighLevelPlanner()
    navigator = ClassicalNavigator()
    monitor = ExecutionMonitor()
    updater = CareMemUpdater()

    instruction = "Go to the third floor."
    current_node = environment.start_node

    logger.log("CARE-Mem toy v0.1 demo")
    logger.log("=" * 28)
    logger.log(f"Instruction: {instruction}")
    logger.log(f"Start: {memory.node_label(current_node)}")
    logger.log()

    subgoal = planner.plan(instruction)
    logger.log("1. Rule-based high-level planner")
    logger.log(f"Subgoal: reach Floor {subgoal.target_floor}")
    logger.log(f"Rationale: {subgoal.rationale}")
    logger.log()

    logger.log("2. Memory before failure")
    logger.log(memory.describe_vertical_routes())
    logger.log()

    first_route = navigator.plan_route(
        memory,
        start_node=current_node,
        target_floor=subgoal.target_floor,
    )
    logger.log("3. Selected route from Map-as-Memory")
    logger.log(f"Route cost: {first_route.cost:.2f}")
    logger.log(memory.describe_path(first_route.path))
    logger.log()

    first_execution = navigator.execute_route(environment, first_route)
    first_event = monitor.inspect(first_execution)
    logger.log("4. Execution monitor")
    logger.log(first_execution.message)
    logger.log(first_event.message)
    logger.log()

    first_report = updater.apply(
        memory,
        execution=first_execution,
        monitor_event=first_event,
    )
    current_node = first_report.current_node
    logger.log("5. Confidence repair after failure")
    logger.log(first_report.format())
    logger.log()

    logger.log("6. Memory after failure")
    logger.log(memory.describe_vertical_routes())
    logger.log()

    replanned_route = navigator.plan_route(
        memory,
        start_node=current_node,
        target_floor=subgoal.target_floor,
    )
    logger.log("7. Replanned route")
    logger.log(f"Replan starts at: {memory.node_label(current_node)}")
    logger.log(f"Route cost: {replanned_route.cost:.2f}")
    logger.log(memory.describe_path(replanned_route.path))
    logger.log()

    second_execution = navigator.execute_route(environment, replanned_route)
    second_event = monitor.inspect(second_execution)
    logger.log("8. Final execution")
    logger.log(second_execution.message)
    logger.log(second_event.message)

    second_report = updater.apply(
        memory,
        execution=second_execution,
        monitor_event=second_event,
    )
    current_node = second_report.current_node
    logger.log(second_report.format())
    logger.log()

    final_floor = int(memory.graph.nodes[current_node]["floor"])
    logger.log("9. Final result")
    if second_execution.success and final_floor == subgoal.target_floor:
        logger.log(
            f"SUCCESS: Robot reached Floor {final_floor} at {memory.node_label(current_node)} "
            "after CARE-Mem repair and replanning."
        )
    else:
        logger.log("FAILURE: Robot did not reach the requested floor.")

    return logger.lines


def main() -> None:
    lines = run_demo()
    output_path = Path(__file__).resolve().parent / "logs" / "example_run.txt"
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
