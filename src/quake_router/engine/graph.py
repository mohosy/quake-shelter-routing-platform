from dataclasses import dataclass

from quake_router.models.schemas import RoadEdge


@dataclass(frozen=True)
class GraphEdge:
    edge_id: str
    from_node: str
    to_node: str
    travel_minutes: float
    damage_risk: float
    blocked: bool


def edge_travel_minutes(edge: RoadEdge) -> float:
    return (edge.distance_km / edge.max_speed_kph) * 60.0


def build_adjacency(edges: list[RoadEdge]) -> dict[str, list[GraphEdge]]:
    adjacency: dict[str, list[GraphEdge]] = {}

    for edge in edges:
        minutes = edge_travel_minutes(edge)

        forward = GraphEdge(
            edge_id=edge.id,
            from_node=edge.start_node,
            to_node=edge.end_node,
            travel_minutes=minutes,
            damage_risk=edge.damage_risk,
            blocked=edge.blocked,
        )
        backward = GraphEdge(
            edge_id=edge.id,
            from_node=edge.end_node,
            to_node=edge.start_node,
            travel_minutes=minutes,
            damage_risk=edge.damage_risk,
            blocked=edge.blocked,
        )

        adjacency.setdefault(forward.from_node, []).append(forward)
        adjacency.setdefault(backward.from_node, []).append(backward)

    return adjacency
