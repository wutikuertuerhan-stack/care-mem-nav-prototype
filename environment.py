"""Toy shopping mall environment for the CARE-Mem v0.1 prototype."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import networkx as nx


NodeId = str
EdgeId = tuple[NodeId, NodeId]


def edge_key(u: NodeId, v: NodeId) -> EdgeId:
    """Return a stable undirected edge key."""
    return tuple(sorted((u, v)))  # type: ignore[return-value]


@dataclass(frozen=True)
class MallNode:
    """A semantic topological place in the toy mall."""

    node_id: NodeId
    label: str
    floor: int
    kind: str


class MallEnvironment:
    """Ground-truth mall graph.

    This object represents what the world really allows during execution.
    It is intentionally separate from MapMemory, which may contain stale or
    overconfident beliefs.
    """

    def __init__(self) -> None:
        self.graph: nx.Graph = nx.Graph()
        self.start_node: NodeId = "f1_atrium"
        self.blocked_edges: set[EdgeId] = {edge_key("f1_elevator", "f2_elevator")}
        self._build_graph()

    def _build_graph(self) -> None:
        nodes = [
            MallNode("f1_atrium", "F1 Atrium", 1, "landmark"),
            MallNode("f1_elevator", "F1 Elevator Lobby", 1, "vertical_access"),
            MallNode("f1_escalator", "F1 Escalator", 1, "vertical_access"),
            MallNode("f1_stairs", "F1 Stairs", 1, "vertical_access"),
            MallNode("f1_bookstore", "F1 Bookstore", 1, "store"),
            MallNode("f1_food_court", "F1 Food Court", 1, "landmark"),
            MallNode("f2_elevator", "F2 Elevator Lobby", 2, "vertical_access"),
            MallNode("f2_escalator", "F2 Escalator", 2, "vertical_access"),
            MallNode("f2_stairs", "F2 Stairs", 2, "vertical_access"),
            MallNode("f2_cinema", "F2 Cinema", 2, "landmark"),
            MallNode("f2_sports", "F2 Sports Store", 2, "store"),
            MallNode("f3_elevator", "F3 Elevator Lobby", 3, "vertical_access"),
            MallNode("f3_escalator", "F3 Escalator", 3, "vertical_access"),
            MallNode("f3_stairs", "F3 Stairs", 3, "vertical_access"),
            MallNode("f3_gallery", "F3 Gallery", 3, "landmark"),
            MallNode("f3_rooftop_cafe", "F3 Rooftop Cafe", 3, "store"),
        ]
        for node in nodes:
            self.graph.add_node(
                node.node_id,
                label=node.label,
                floor=node.floor,
                kind=node.kind,
            )

        def add_edge(
            u: NodeId,
            v: NodeId,
            *,
            route: str,
            distance: float,
            initial_confidence: float,
        ) -> None:
            self.graph.add_edge(
                u,
                v,
                route=route,
                distance=distance,
                initial_confidence=initial_confidence,
                is_blocked=edge_key(u, v) in self.blocked_edges,
            )

        # Floor 1 topology.
        add_edge("f1_atrium", "f1_elevator", route="hallway", distance=1.0, initial_confidence=0.90)
        add_edge("f1_atrium", "f1_escalator", route="hallway", distance=1.3, initial_confidence=0.88)
        add_edge("f1_atrium", "f1_stairs", route="hallway", distance=1.6, initial_confidence=0.86)
        add_edge("f1_atrium", "f1_bookstore", route="storefront", distance=0.8, initial_confidence=0.84)
        add_edge("f1_atrium", "f1_food_court", route="hallway", distance=1.2, initial_confidence=0.85)

        # Floor 2 topology.
        add_edge("f2_elevator", "f2_escalator", route="hallway", distance=1.1, initial_confidence=0.88)
        add_edge("f2_escalator", "f2_stairs", route="hallway", distance=1.0, initial_confidence=0.86)
        add_edge("f2_escalator", "f2_cinema", route="landmark", distance=1.1, initial_confidence=0.84)
        add_edge("f2_stairs", "f2_sports", route="storefront", distance=1.2, initial_confidence=0.82)

        # Floor 3 topology.
        add_edge("f3_elevator", "f3_escalator", route="hallway", distance=1.1, initial_confidence=0.88)
        add_edge("f3_escalator", "f3_stairs", route="hallway", distance=1.0, initial_confidence=0.86)
        add_edge("f3_escalator", "f3_gallery", route="landmark", distance=1.0, initial_confidence=0.84)
        add_edge("f3_gallery", "f3_rooftop_cafe", route="storefront", distance=0.9, initial_confidence=0.82)

        # Vertical routes. Memory initially trusts the elevator most, even
        # though the first elevator edge is blocked in the ground truth.
        add_edge("f1_elevator", "f2_elevator", route="elevator", distance=0.8, initial_confidence=0.95)
        add_edge("f2_elevator", "f3_elevator", route="elevator", distance=0.8, initial_confidence=0.95)
        add_edge("f1_escalator", "f2_escalator", route="escalator", distance=1.4, initial_confidence=0.74)
        add_edge("f2_escalator", "f3_escalator", route="escalator", distance=1.4, initial_confidence=0.74)
        add_edge("f1_stairs", "f2_stairs", route="stairs", distance=1.8, initial_confidence=0.68)
        add_edge("f2_stairs", "f3_stairs", route="stairs", distance=1.8, initial_confidence=0.68)

    def is_edge_traversable(self, u: NodeId, v: NodeId) -> bool:
        """Return whether the robot can actually traverse the edge now."""
        return self.graph.has_edge(u, v) and edge_key(u, v) not in self.blocked_edges

    def edge_label(self, u: NodeId, v: NodeId) -> str:
        data = self.graph[u][v]
        return f"{self.node_label(u)} -> {self.node_label(v)} ({data['route']})"

    def node_label(self, node_id: NodeId) -> str:
        return str(self.graph.nodes[node_id]["label"])

    def floor_nodes(self, floor: int) -> list[NodeId]:
        return [
            node_id
            for node_id, data in self.graph.nodes(data=True)
            if int(data["floor"]) == floor
        ]

    def format_path(self, path: Iterable[NodeId]) -> str:
        return " -> ".join(self.node_label(node_id) for node_id in path)
