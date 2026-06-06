"""Classical navigation and execution monitoring for the toy prototype."""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx

from environment import EdgeId, MallEnvironment, NodeId, edge_key
from memory import MapMemory


@dataclass(frozen=True)
class RoutePlan:
    """A confidence-aware shortest path through remembered topology."""

    path: list[NodeId]
    target_node: NodeId
    cost: float


@dataclass(frozen=True)
class ExecutionResult:
    """Result of trying to execute a route in the ground-truth environment."""

    success: bool
    attempted_path: list[NodeId]
    current_node: NodeId
    successful_edges: list[EdgeId]
    failed_edge: EdgeId | None
    message: str


@dataclass(frozen=True)
class MonitorEvent:
    """Execution monitor output consumed by CARE-Mem."""

    success: bool
    message: str
    failed_edge: EdgeId | None


class ClassicalNavigator:
    """NetworkX shortest-path navigator over the current Map-as-Memory."""

    def plan_route(
        self,
        memory: MapMemory,
        *,
        start_node: NodeId,
        target_floor: int,
    ) -> RoutePlan:
        candidate_graph = memory.candidate_graph()
        target_nodes = memory.nodes_on_floor(target_floor)
        best_path: list[NodeId] | None = None
        best_target: NodeId | None = None
        best_cost = float("inf")

        for target_node in target_nodes:
            if target_node not in candidate_graph:
                continue
            try:
                path = nx.shortest_path(
                    candidate_graph,
                    source=start_node,
                    target=target_node,
                    weight="planning_weight",
                )
                cost = nx.path_weight(candidate_graph, path, weight="planning_weight")
            except nx.NetworkXNoPath:
                continue

            if cost < best_cost:
                best_path = list(path)
                best_target = target_node
                best_cost = float(cost)

        if best_path is None or best_target is None:
            raise RuntimeError(
                f"No remembered route from {start_node!r} to floor {target_floor}."
            )

        return RoutePlan(path=best_path, target_node=best_target, cost=best_cost)

    def execute_route(
        self,
        environment: MallEnvironment,
        route: RoutePlan,
    ) -> ExecutionResult:
        """Execute a remembered route against ground truth."""
        successful_edges: list[EdgeId] = []
        attempted_path = [route.path[0]]

        for u, v in zip(route.path, route.path[1:]):
            if not environment.is_edge_traversable(u, v):
                return ExecutionResult(
                    success=False,
                    attempted_path=attempted_path,
                    current_node=u,
                    successful_edges=successful_edges,
                    failed_edge=edge_key(u, v),
                    message=(
                        "Execution failed: "
                        f"{environment.edge_label(u, v)} is blocked in the real mall."
                    ),
                )

            successful_edges.append(edge_key(u, v))
            attempted_path.append(v)

        return ExecutionResult(
            success=True,
            attempted_path=attempted_path,
            current_node=route.path[-1],
            successful_edges=successful_edges,
            failed_edge=None,
            message="Execution succeeded: reached a node on the target floor.",
        )


class ExecutionMonitor:
    """Minimal monitor that turns navigator feedback into a repair event."""

    def inspect(self, result: ExecutionResult) -> MonitorEvent:
        if result.success:
            return MonitorEvent(
                success=True,
                message="Monitor: route execution completed successfully.",
                failed_edge=None,
            )
        return MonitorEvent(
            success=False,
            message=f"Monitor: detected blocked edge {result.failed_edge}.",
            failed_edge=result.failed_edge,
        )
