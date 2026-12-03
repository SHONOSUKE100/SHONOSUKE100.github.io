"""A made-up town as a graph, and random walks over it.

Two grid districts sit on either side of a river and are joined by two bridges. A small
village hangs off the east district by a single long road. Each place gets a meaningless ID,
so the walks carry no coordinates and no hint of the layout.
"""
from __future__ import annotations

import networkx as nx
import numpy as np


def build_town(seed: int = 0) -> tuple[nx.Graph, dict, dict]:
    g = nx.Graph()
    pos, district = {}, {}

    def add_grid(name, x0, y0, w, h):
        for i in range(w):
            for j in range(h):
                node = (name, i, j)
                g.add_node(node)
                pos[node], district[node] = (x0 + i, y0 + j), name
                if i:
                    g.add_edge(node, (name, i - 1, j))
                if j:
                    g.add_edge(node, (name, i, j - 1))

    add_grid("west", 0, 0, 8, 8)
    add_grid("east", 10, 0, 8, 8)
    add_grid("village", 13, 13, 5, 5)
    for j in (1, 6):  # two bridges over the river between x = 7 and x = 10
        bridge = ("bridge", j)
        g.add_node(bridge)
        pos[bridge], district[bridge] = (8.5, j), "bridge"
        g.add_edge(("west", 7, j), bridge)
        g.add_edge(bridge, ("east", 0, j))
    prev = ("east", 5, 7)
    for k in range(4):  # one road up to the village
        road = ("road", k)
        g.add_node(road)
        pos[road], district[road] = (15, 8 + k + 0.25 * k), "road"
        g.add_edge(prev, road)
        prev = road
    g.add_edge(prev, ("village", 2, 0))

    # Replace every node with a meaningless ID such as "P037".
    rng = np.random.default_rng(seed)
    ids = [f"P{k:03d}" for k in rng.permutation(g.number_of_nodes())]
    mapping = dict(zip(g.nodes, ids))
    g = nx.relabel_nodes(g, mapping)
    return g, {mapping[n]: p for n, p in pos.items()}, {mapping[n]: d for n, d in district.items()}


def random_walks(g: nx.Graph, walks_per_node: int, length: int, seed: int) -> list[list[str]]:
    rng = np.random.default_rng(seed)
    nodes = list(g.nodes)
    neighbors = {n: list(g.neighbors(n)) for n in nodes}
    walks = []
    for _ in range(walks_per_node):
        for start in rng.permutation(nodes):
            walk = [start]
            while len(walk) < length:
                nbrs = neighbors[walk[-1]]
                walk.append(nbrs[rng.integers(len(nbrs))])
            walks.append(walk)
    return walks
