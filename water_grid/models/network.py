from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass
class Node:
    name: str


@dataclass
class Edge:
    source: str
    target: str
    capacity_m3_per_h: float


@dataclass
class Network:
    nodes: List[Node]
    edges: List[Edge]


def demo_network() -> Network:
    nodes = [Node(name=f"City{i}") for i in range(5)]
    edges = [Edge(source="City0", target=f"City{i}", capacity_m3_per_h=150.0) for i in range(1, 5)]
    return Network(nodes=nodes, edges=edges)
