from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class GeoNode(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    role: Literal["intersection", "shelter", "neighborhood", "hub"] = "intersection"


class RoadEdge(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    start_node: str = Field(min_length=1, max_length=64)
    end_node: str = Field(min_length=1, max_length=64)
    distance_km: float = Field(gt=0)
    max_speed_kph: float = Field(gt=1, default=35)
    damage_risk: float = Field(ge=0, le=1, default=0.2)
    blocked: bool = False


class NeighborhoodDemand(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    node_id: str = Field(min_length=1, max_length=64)
    people: int = Field(gt=0)
    priority: int = Field(ge=1, le=5, default=3)
    accessibility_ratio: float = Field(ge=0, le=1, default=0.2)


class Shelter(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    node_id: str = Field(min_length=1, max_length=64)
    capacity: int = Field(gt=0)
    current_occupancy: int = Field(ge=0, default=0)
    seismic_rating: float = Field(ge=0, le=1, default=0.8)
    accepts_accessibility: bool = True

    @model_validator(mode="after")
    def validate_occupancy(self) -> "Shelter":
        if self.current_occupancy > self.capacity:
            raise ValueError("current_occupancy cannot exceed capacity")
        return self


class ScenarioInput(BaseModel):
    name: str = Field(default="earthquake-scenario", min_length=3, max_length=128)
    nodes: list[GeoNode]
    edges: list[RoadEdge]
    neighborhoods: list[NeighborhoodDemand]
    shelters: list[Shelter]

    @model_validator(mode="after")
    def validate_relations(self) -> "ScenarioInput":
        node_ids = {node.id for node in self.nodes}
        if len(node_ids) != len(self.nodes):
            raise ValueError("node ids must be unique")

        for edge in self.edges:
            if edge.start_node not in node_ids or edge.end_node not in node_ids:
                raise ValueError(f"edge {edge.id} references unknown node")

        shelter_ids = {shelter.id for shelter in self.shelters}
        if len(shelter_ids) != len(self.shelters):
            raise ValueError("shelter ids must be unique")

        neighborhood_ids = {group.id for group in self.neighborhoods}
        if len(neighborhood_ids) != len(self.neighborhoods):
            raise ValueError("neighborhood ids must be unique")

        for group in self.neighborhoods:
            if group.node_id not in node_ids:
                raise ValueError(f"neighborhood {group.id} references unknown node")

        for shelter in self.shelters:
            if shelter.node_id not in node_ids:
                raise ValueError(f"shelter {shelter.id} references unknown node")

        return self


class RoutePlan(BaseModel):
    node_path: list[str]
    edge_path: list[str]
    travel_minutes: float
    risk_score: float


class AssignmentDecision(BaseModel):
    neighborhood_id: str
    shelter_id: str
    assigned_people: int
    unassigned_people: int = 0
    route: Optional[RoutePlan] = None
    cost_per_person: float
    priority_score: int


class SolveMetrics(BaseModel):
    total_people: int
    assigned_people: int
    unassigned_people: int
    average_travel_minutes: float
    max_route_risk: float
    solve_time_ms: int
    blocked_edges: int
    used_shelter_capacity: dict[str, int]


class SolveResponse(BaseModel):
    scenario_name: str
    assignments: list[AssignmentDecision]
    metrics: SolveMetrics
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AftershockSimulationRequest(BaseModel):
    scenario: ScenarioInput
    magnitudes: list[float] = Field(min_length=1)
    seed: int = 42


class AftershockStepResult(BaseModel):
    event_index: int
    magnitude: float
    newly_blocked_edges: list[str]
    solve: SolveResponse


class AftershockSimulationResponse(BaseModel):
    scenario_name: str
    results: list[AftershockStepResult]
