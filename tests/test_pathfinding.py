from quake_router.engine.graph import build_adjacency
from quake_router.engine.pathfinding import risk_aware_a_star
from quake_router.models.schemas import GeoNode, RoadEdge


def test_risk_aware_astar_avoids_blocked_edge() -> None:
    nodes = {
        "a": GeoNode(id="a", lat=34.0, lon=-118.0),
        "b": GeoNode(id="b", lat=34.001, lon=-118.001),
        "c": GeoNode(id="c", lat=34.002, lon=-118.002),
        "d": GeoNode(id="d", lat=34.003, lon=-118.003),
    }

    edges = [
        RoadEdge(id="ab", start_node="a", end_node="b", distance_km=1.0, damage_risk=0.1),
        RoadEdge(
            id="bc",
            start_node="b",
            end_node="c",
            distance_km=1.0,
            damage_risk=0.1,
            blocked=True,
        ),
        RoadEdge(id="ad", start_node="a", end_node="d", distance_km=1.2, damage_risk=0.2),
        RoadEdge(id="dc", start_node="d", end_node="c", distance_km=1.0, damage_risk=0.2),
    ]

    route = risk_aware_a_star(
        start_node="a",
        goal_node="c",
        nodes_by_id=nodes,
        adjacency=build_adjacency(edges),
    )

    assert route is not None
    assert route.node_path == ["a", "d", "c"]
    assert route.edge_path == ["ad", "dc"]
