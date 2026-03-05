from quake_router.engine.optimizer import ShelterRoutingOptimizer
from quake_router.models.schemas import (
    GeoNode,
    NeighborhoodDemand,
    RoadEdge,
    ScenarioInput,
    Shelter,
)


def test_optimizer_respects_capacity_limits() -> None:
    scenario = ScenarioInput(
        name="capacity-check",
        nodes=[
            GeoNode(id="nb", lat=34.0, lon=-118.0),
            GeoNode(id="mid", lat=34.01, lon=-118.01),
            GeoNode(id="s1", lat=34.02, lon=-118.02),
            GeoNode(id="s2", lat=34.03, lon=-118.03),
        ],
        edges=[
            RoadEdge(id="e1", start_node="nb", end_node="mid", distance_km=1.0),
            RoadEdge(id="e2", start_node="mid", end_node="s1", distance_km=1.0),
            RoadEdge(id="e3", start_node="mid", end_node="s2", distance_km=1.0),
        ],
        neighborhoods=[
            NeighborhoodDemand(
                id="grp",
                node_id="nb",
                people=100,
                priority=5,
                accessibility_ratio=0.2,
            )
        ],
        shelters=[
            Shelter(
                id="sh1",
                node_id="s1",
                capacity=50,
                current_occupancy=0,
                seismic_rating=0.9,
            ),
            Shelter(
                id="sh2",
                node_id="s2",
                capacity=30,
                current_occupancy=0,
                seismic_rating=0.9,
            ),
        ],
    )

    result = ShelterRoutingOptimizer().solve(scenario)

    assert result.metrics.assigned_people == 80
    assert result.metrics.unassigned_people == 20
    assert any(
        a.shelter_id == "UNASSIGNED" and a.unassigned_people == 20
        for a in result.assignments
    )


def test_optimizer_prefers_accessible_shelter_when_costs_similar() -> None:
    scenario = ScenarioInput(
        name="accessibility-check",
        nodes=[
            GeoNode(id="nb", lat=34.0, lon=-118.0),
            GeoNode(id="mid", lat=34.01, lon=-118.01),
            GeoNode(id="s1", lat=34.02, lon=-118.02),
            GeoNode(id="s2", lat=34.02, lon=-118.02),
        ],
        edges=[
            RoadEdge(id="e1", start_node="nb", end_node="mid", distance_km=1.0),
            RoadEdge(id="e2", start_node="mid", end_node="s1", distance_km=1.0),
            RoadEdge(id="e3", start_node="mid", end_node="s2", distance_km=1.0),
        ],
        neighborhoods=[
            NeighborhoodDemand(
                id="grp",
                node_id="nb",
                people=20,
                priority=5,
                accessibility_ratio=0.7,
            )
        ],
        shelters=[
            Shelter(
                id="sh_access",
                node_id="s1",
                capacity=20,
                seismic_rating=0.9,
                accepts_accessibility=True,
            ),
            Shelter(
                id="sh_no_access",
                node_id="s2",
                capacity=20,
                seismic_rating=0.9,
                accepts_accessibility=False,
            ),
        ],
    )

    result = ShelterRoutingOptimizer().solve(scenario)

    assigned_access = sum(
        a.assigned_people for a in result.assignments if a.shelter_id == "sh_access"
    )
    assigned_no_access = sum(
        a.assigned_people for a in result.assignments if a.shelter_id == "sh_no_access"
    )

    assert assigned_access == 20
    assert assigned_no_access == 0
