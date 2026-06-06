"""CARE-Mem confidence update rules."""

from __future__ import annotations

from dataclasses import dataclass

from environment import EdgeId, NodeId
from memory import MapMemory
from navigator import ExecutionResult, MonitorEvent


@dataclass(frozen=True)
class CareMemReport:
    """Summary of one CARE-Mem update pass."""

    aged_memory: bool
    reinforced_edges: list[EdgeId]
    failed_edge: EdgeId | None
    confidence_before: float | None
    confidence_after: float | None
    new_status: str | None
    current_node: NodeId

    def format(self) -> str:
        lines = ["CARE-Mem update:"]
        if self.aged_memory:
            lines.append("  - Aged old node/edge memories by a small decay.")
        if self.reinforced_edges:
            joined = ", ".join(f"{u}<->{v}" for u, v in self.reinforced_edges)
            lines.append(f"  - Reinforced successful traversal(s): {joined}.")
        if self.failed_edge is not None:
            u, v = self.failed_edge
            lines.append(
                "  - Penalized failed edge "
                f"{u}<->{v}: confidence {self.confidence_before:.2f} "
                f"-> {self.confidence_after:.2f}, status={self.new_status}."
            )
        lines.append(f"  - Robot remains at remembered current node: {self.current_node}.")
        return "\n".join(lines)


class CareMemUpdater:
    """Applies confidence-aware repair rules to Map-as-Memory."""

    def apply(
        self,
        memory: MapMemory,
        *,
        execution: ExecutionResult,
        monitor_event: MonitorEvent,
    ) -> CareMemReport:
        # Aging happens on every execution cycle, including failures. Recent
        # confirmed observations are then reinforced back up.
        memory.age()

        if execution.attempted_path:
            memory.reinforce_successful_traversal(execution.attempted_path)

        confidence_before: float | None = None
        confidence_after: float | None = None
        new_status: str | None = None

        if not monitor_event.success and monitor_event.failed_edge is not None:
            u, v = monitor_event.failed_edge
            confidence_before, confidence_after, new_status = memory.penalize_blocked_edge(u, v)

        return CareMemReport(
            aged_memory=True,
            reinforced_edges=execution.successful_edges,
            failed_edge=monitor_event.failed_edge,
            confidence_before=confidence_before,
            confidence_after=confidence_after,
            new_status=new_status,
            current_node=execution.current_node,
        )
