import heapq
from dataclasses import dataclass


@dataclass
class FlowEdge:
    to: str
    rev: int
    capacity: int
    cost: int
    original_capacity: int


class MinCostMaxFlow:
    def __init__(self) -> None:
        self.graph: dict[str, list[FlowEdge]] = {}

    def add_node(self, node: str) -> None:
        self.graph.setdefault(node, [])

    def add_edge(self, from_node: str, to_node: str, capacity: int, cost: int) -> tuple[str, int]:
        if capacity < 0:
            raise ValueError("capacity must be >= 0")

        self.add_node(from_node)
        self.add_node(to_node)

        forward = FlowEdge(
            to=to_node,
            rev=len(self.graph[to_node]),
            capacity=capacity,
            cost=cost,
            original_capacity=capacity,
        )
        backward = FlowEdge(
            to=from_node,
            rev=len(self.graph[from_node]),
            capacity=0,
            cost=-cost,
            original_capacity=0,
        )

        self.graph[from_node].append(forward)
        self.graph[to_node].append(backward)

        return from_node, len(self.graph[from_node]) - 1

    def flow_on_edge(self, handle: tuple[str, int]) -> int:
        node, index = handle
        edge = self.graph[node][index]
        return edge.original_capacity - edge.capacity

    def min_cost_max_flow(self, source: str, sink: str, max_flow: int) -> tuple[int, int]:
        self.add_node(source)
        self.add_node(sink)

        potential: dict[str, float] = {node: 0.0 for node in self.graph}
        flow = 0
        cost = 0

        while flow < max_flow:
            dist: dict[str, float] = {node: float("inf") for node in self.graph}
            prev_node: dict[str, str] = {}
            prev_edge_index: dict[str, int] = {}

            dist[source] = 0.0
            pq: list[tuple[float, str]] = [(0.0, source)]

            while pq:
                current_dist, u = heapq.heappop(pq)
                if current_dist > dist[u]:
                    continue

                for edge_index, edge in enumerate(self.graph[u]):
                    if edge.capacity <= 0:
                        continue

                    v = edge.to
                    reduced_cost = edge.cost + potential[u] - potential[v]
                    candidate = dist[u] + reduced_cost

                    if candidate >= dist[v]:
                        continue

                    dist[v] = candidate
                    prev_node[v] = u
                    prev_edge_index[v] = edge_index
                    heapq.heappush(pq, (candidate, v))

            if sink not in prev_node:
                break

            for node in self.graph:
                if dist[node] < float("inf"):
                    potential[node] += dist[node]

            add_flow = max_flow - flow
            v = sink
            while v != source:
                u = prev_node[v]
                edge = self.graph[u][prev_edge_index[v]]
                add_flow = min(add_flow, edge.capacity)
                v = u

            v = sink
            while v != source:
                u = prev_node[v]
                edge_index = prev_edge_index[v]
                edge = self.graph[u][edge_index]
                reverse_edge = self.graph[edge.to][edge.rev]

                edge.capacity -= add_flow
                reverse_edge.capacity += add_flow
                v = u

            flow += add_flow
            cost += int(add_flow * potential[sink])

        return flow, cost
