import heapq
import math
from dataclasses import dataclass
from typing import Optional

from quake_router.engine.graph import GraphEdge
from quake_router.models.schemas import GeoNode


@dataclass(frozen=True)
class RouteCandidate:
    node_path: list[str]
    edge_path: list[str]
    travel_minutes: float
    risk_score: float
    composite_cost: float


def haversine_km(a: GeoNode, b: GeoNode) -> float:
    radius_km = 6371.0

    lat1, lon1 = math.radians(a.lat), math.radians(a.lon)
    lat2, lon2 = math.radians(b.lat), math.radians(b.lon)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return 2 * radius_km * math.asin(math.sqrt(h))


def heuristic_minutes(current: GeoNode, goal: GeoNode) -> float:
    avg_speed_kph = 35.0
    return (haversine_km(current, goal) / avg_speed_kph) * 60.0


def risk_aware_a_star(
    start_node: str,
    goal_node: str,
    nodes_by_id: dict[str, GeoNode],
    adjacency: dict[str, list[GraphEdge]],
    risk_weight: float = 2.2,
) -> Optional[RouteCandidate]:
    if start_node == goal_node:
        return RouteCandidate(
            node_path=[start_node],
            edge_path=[],
            travel_minutes=0.0,
            risk_score=0.0,
            composite_cost=0.0,
        )

    if start_node not in nodes_by_id or goal_node not in nodes_by_id:
        return None

    open_heap: list[tuple[float, str]] = [(0.0, start_node)]
    g_score: dict[str, float] = {start_node: 0.0}
    travel_minutes: dict[str, float] = {start_node: 0.0}
    risk_minutes: dict[str, float] = {start_node: 0.0}

    came_from: dict[str, tuple[str, GraphEdge]] = {}

    while open_heap:
        _, current = heapq.heappop(open_heap)
        if current == goal_node:
            break

        for edge in adjacency.get(current, []):
            if edge.blocked:
                continue

            step_cost = edge.travel_minutes * (1.0 + risk_weight * edge.damage_risk)
            candidate_g = g_score[current] + step_cost

            if candidate_g >= g_score.get(edge.to_node, float("inf")):
                continue

            came_from[edge.to_node] = (current, edge)
            g_score[edge.to_node] = candidate_g
            travel_minutes[edge.to_node] = travel_minutes[current] + edge.travel_minutes
            risk_minutes[edge.to_node] = (
                risk_minutes[current] + edge.travel_minutes * edge.damage_risk
            )

            estimate = candidate_g + heuristic_minutes(
                nodes_by_id[edge.to_node],
                nodes_by_id[goal_node],
            )
            heapq.heappush(open_heap, (estimate, edge.to_node))

    if goal_node not in came_from:
        return None

    node_path: list[str] = [goal_node]
    edge_path: list[str] = []

    cursor = goal_node
    while cursor != start_node:
        prev_node, via_edge = came_from[cursor]
        node_path.append(prev_node)
        edge_path.append(via_edge.edge_id)
        cursor = prev_node

    node_path.reverse()
    edge_path.reverse()

    total_travel = travel_minutes[goal_node]
    total_risk = risk_minutes[goal_node]
    normalized_risk = total_risk / total_travel if total_travel > 0 else 0.0

    return RouteCandidate(
        node_path=node_path,
        edge_path=edge_path,
        travel_minutes=total_travel,
        risk_score=normalized_risk,
        composite_cost=g_score[goal_node],
    )
