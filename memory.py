"""Confidence-aware Map-as-Memory representation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import networkx as nx

from environment import EdgeId, MallEnvironment, NodeId, edge_key


OPEN = "open"
SUSPECT = "suspect"
BLOCKED = "blocked"


@dataclass(frozen=True)
class EdgeMemorySnapshot:
    """Human-readable edge memory state for logging."""

    u: NodeId
    v: NodeId
    route: str
    confidence: float
    status: str


class MapMemory:
    """Topological map-as-memory with confidence attached to nodes and edges."""

    def __init__(self, graph: nx.Graph) -> None:
        self.graph = graph

    @classmethod
    def from_environment(cls, environment: MallEnvironment) -> "MapMemory":
        """Create initial memory from the mall layout.

        The layout is copied from the environment, but ground-truth blockage is
        not copied into memory. This models stale/incorrect robot memory.
        """
        memory_graph = nx.Graph()
        for node_id, data in environment.graph.nodes(data=True):
            memory_graph.add_node(
                node_id,
                label=data["label"],
                floor=data["floor"],
                kind=data["kind"],
                confidence=0.90,
                last_seen_age=0,
            )

        for u, v, data in environment.graph.edges(data=True):
            memory_graph.add_edge(
                u,
                v,
                route=data["route"],
                distance=data["distance"],
                confidence=data["initial_confidence"],
                status=OPEN,
                last_seen_age=0,
            )
        return cls(memory_graph)

    def candidate_graph(self, *, minimum_confidence: float = 0.30) -> nx.Graph:
        """Return the planner's current usable graph.

        Blocked edges and very low-confidence edges are removed. Remaining edges
        are weighted by both distance and confidence so the planner prefers
        reliable remembered routes.
        """
        candidate = nx.Graph()
        for node_id, data in self.graph.nodes(data=True):
            candidate.add_node(node_id, **data)

        for u, v, data in self.graph.edges(data=True):
            confidence = float(data["confidence"])
            if data["status"] == BLOCKED or confidence < minimum_confidence:
                continue
            confidence_penalty = 1.0 + (1.0 - confidence) * 2.0
            candidate.add_edge(
                u,
                v,
                **data,
                planning_weight=float(data["distance"]) * confidence_penalty,
            )
        return candidate

    def nodes_on_floor(self, floor: int) -> list[NodeId]:
        return [
            node_id
            for node_id, data in self.graph.nodes(data=True)
            if int(data["floor"]) == floor
        ]

    def edge_confidence(self, u: NodeId, v: NodeId) -> float:
        return float(self.graph[u][v]["confidence"])

    def edge_status(self, u: NodeId, v: NodeId) -> str:
        return str(self.graph[u][v]["status"])

    def age(self, *, node_decay: float = 0.01, edge_decay: float = 0.02) -> None:
        """Slowly reduce confidence for old memories."""
        for _, data in self.graph.nodes(data=True):
            data["confidence"] = max(0.05, float(data["confidence"]) - node_decay)
            data["last_seen_age"] = int(data["last_seen_age"]) + 1

        for _, _, data in self.graph.edges(data=True):
            data["confidence"] = max(0.05, float(data["confidence"]) - edge_decay)
            data["last_seen_age"] = int(data["last_seen_age"]) + 1

    def reinforce_successful_traversal(
        self,
        path: Iterable[NodeId],
        *,
        node_gain: float = 0.04,
        edge_gain: float = 0.08,
    ) -> None:
        """Increase confidence for nodes and edges confirmed by execution."""
        node_list = list(path)
        for node_id in node_list:
            data = self.graph.nodes[node_id]
            data["confidence"] = min(1.0, float(data["confidence"]) + node_gain)
            data["last_seen_age"] = 0

        for u, v in zip(node_list, node_list[1:]):
            data = self.graph[u][v]
            data["confidence"] = min(1.0, float(data["confidence"]) + edge_gain)
            data["last_seen_age"] = 0
            if data["status"] == SUSPECT and float(data["confidence"]) >= 0.50:
                data["status"] = OPEN

    def penalize_blocked_edge(
        self,
        u: NodeId,
        v: NodeId,
        *,
        confidence_drop: float = 0.78,
        suspect_threshold: float = 0.50,
        blocked_threshold: float = 0.25,
    ) -> tuple[float, float, str]:
        """Decrease confidence and mark a failed edge suspect or blocked."""
        data = self.graph[u][v]
        before = float(data["confidence"])
        after = max(0.0, before - confidence_drop)
        data["confidence"] = after
        data["last_seen_age"] = 0

        if after <= blocked_threshold:
            data["status"] = BLOCKED
        elif after <= suspect_threshold:
            data["status"] = SUSPECT
        else:
            data["status"] = OPEN

        return before, after, str(data["status"])

    def describe_vertical_routes(self) -> str:
        """Summarize elevator, escalator, and stairs memory state."""
        snapshots = self._vertical_edge_snapshots()
        lines = ["Route memory:"]
        for snapshot in snapshots:
            u_label = self.node_label(snapshot.u)
            v_label = self.node_label(snapshot.v)
            lines.append(
                f"  - {snapshot.route:9s} {u_label} <-> {v_label}: "
                f"confidence={snapshot.confidence:.2f}, status={snapshot.status}"
            )
        return "\n".join(lines)

    def describe_path(self, path: Iterable[NodeId]) -> str:
        nodes = list(path)
        if len(nodes) < 2:
            return self.node_label(nodes[0]) if nodes else "<empty path>"

        lines = [self.node_label(nodes[0])]
        for u, v in zip(nodes, nodes[1:]):
            data = self.graph[u][v]
            lines.append(
                "  -> "
                f"{self.node_label(v)} "
                f"[{data['route']}, confidence={float(data['confidence']):.2f}, "
                f"status={data['status']}]"
            )
        return "\n".join(lines)

    def node_label(self, node_id: NodeId) -> str:
        return str(self.graph.nodes[node_id]["label"])

    def edge_route(self, edge: EdgeId) -> str:
        u, v = edge
        return str(self.graph[u][v]["route"])

    def _vertical_edge_snapshots(self) -> list[EdgeMemorySnapshot]:
        snapshots: list[EdgeMemorySnapshot] = []
        for u, v, data in self.graph.edges(data=True):
            if data["route"] not in {"elevator", "escalator", "stairs"}:
                continue
            first, second = edge_key(u, v)
            snapshots.append(
                EdgeMemorySnapshot(
                    u=first,
                    v=second,
                    route=str(data["route"]),
                    confidence=float(data["confidence"]),
                    status=str(data["status"]),
                )
            )
        route_order = {"elevator": 0, "escalator": 1, "stairs": 2}
        snapshots.sort(
            key=lambda item: (
                route_order.get(item.route, 99),
                self.graph.nodes[item.u]["floor"],
                self.graph.nodes[item.v]["floor"],
            )
        )
        return snapshots
