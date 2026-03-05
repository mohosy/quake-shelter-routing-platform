import time
from collections import defaultdict

from quake_router.engine.graph import build_adjacency
from quake_router.engine.min_cost_flow import MinCostMaxFlow
from quake_router.engine.pathfinding import RouteCandidate, risk_aware_a_star
from quake_router.models.schemas import (
    AssignmentDecision,
    RoutePlan,
    ScenarioInput,
    SolveMetrics,
    SolveResponse,
)


class ShelterRoutingOptimizer:
    def __init__(self, risk_weight: float = 2.2) -> None:
        self.risk_weight = risk_weight

    def _person_cost(
        self,
        route: RouteCandidate,
        neighborhood_priority: int,
        shelter_rating: float,
        accessibility_ratio: float,
        shelter_accessible: bool,
    ) -> float:
        base = route.travel_minutes
        risk_penalty = route.risk_score * 48.0
        seismic_penalty = (1.0 - shelter_rating) * 55.0
        accessibility_penalty = (
            95.0 if accessibility_ratio >= 0.2 and not shelter_accessible else 0.0
        )
        priority_discount = neighborhood_priority * 4.0

        return max(
            1.0,
            base + risk_penalty + seismic_penalty + accessibility_penalty - priority_discount,
        )

    def solve(self, scenario: ScenarioInput) -> SolveResponse:
        started = time.time()

        nodes_by_id = {node.id: node for node in scenario.nodes}
        adjacency = build_adjacency(scenario.edges)

        mcmf = MinCostMaxFlow()
        source = "source"
        sink = "sink"

        mcmf.add_node(source)
        mcmf.add_node(sink)

        route_lookup: dict[tuple[str, str], RouteCandidate] = {}
        transport_edges: list[tuple[tuple[str, int], str, str, float, int]] = []

        total_people = 0

        for neighborhood in scenario.neighborhoods:
            n_node = f"n:{neighborhood.id}"
            mcmf.add_edge(source, n_node, neighborhood.people, 0)
            total_people += neighborhood.people

        for shelter in scenario.shelters:
            s_node = f"s:{shelter.id}"
            available = max(0, shelter.capacity - shelter.current_occupancy)
            mcmf.add_edge(s_node, sink, available, 0)

        for neighborhood in scenario.neighborhoods:
            n_node = f"n:{neighborhood.id}"
            for shelter in scenario.shelters:
                route = risk_aware_a_star(
                    start_node=neighborhood.node_id,
                    goal_node=shelter.node_id,
                    nodes_by_id=nodes_by_id,
                    adjacency=adjacency,
                    risk_weight=self.risk_weight,
                )
                if route is None:
                    continue

                route_lookup[(neighborhood.id, shelter.id)] = route
                cost_per_person = self._person_cost(
                    route=route,
                    neighborhood_priority=neighborhood.priority,
                    shelter_rating=shelter.seismic_rating,
                    accessibility_ratio=neighborhood.accessibility_ratio,
                    shelter_accessible=shelter.accepts_accessibility,
                )
                cost_units = int(round(cost_per_person * 100))

                handle = mcmf.add_edge(
                    n_node,
                    f"s:{shelter.id}",
                    neighborhood.people,
                    cost_units,
                )
                transport_edges.append(
                    (handle, neighborhood.id, shelter.id, cost_per_person, neighborhood.priority)
                )

        max_flow = sum(group.people for group in scenario.neighborhoods)
        assigned_people, _ = mcmf.min_cost_max_flow(source, sink, max_flow)

        assigned_by_neighborhood: dict[str, int] = defaultdict(int)
        used_shelter_capacity: dict[str, int] = defaultdict(int)
        assignments: list[AssignmentDecision] = []

        weighted_travel_sum = 0.0
        max_route_risk = 0.0

        for handle, neighborhood_id, shelter_id, person_cost, priority in transport_edges:
            flow = mcmf.flow_on_edge(handle)
            if flow <= 0:
                continue

            route = route_lookup[(neighborhood_id, shelter_id)]
            assigned_by_neighborhood[neighborhood_id] += flow
            used_shelter_capacity[shelter_id] += flow

            weighted_travel_sum += route.travel_minutes * flow
            max_route_risk = max(max_route_risk, route.risk_score)

            assignments.append(
                AssignmentDecision(
                    neighborhood_id=neighborhood_id,
                    shelter_id=shelter_id,
                    assigned_people=flow,
                    unassigned_people=0,
                    route=RoutePlan(
                        node_path=route.node_path,
                        edge_path=route.edge_path,
                        travel_minutes=round(route.travel_minutes, 2),
                        risk_score=round(route.risk_score, 4),
                    ),
                    cost_per_person=round(person_cost, 2),
                    priority_score=priority,
                )
            )

        for neighborhood in scenario.neighborhoods:
            assigned = assigned_by_neighborhood.get(neighborhood.id, 0)
            unassigned = neighborhood.people - assigned
            if unassigned <= 0:
                continue

            assignments.append(
                AssignmentDecision(
                    neighborhood_id=neighborhood.id,
                    shelter_id="UNASSIGNED",
                    assigned_people=0,
                    unassigned_people=unassigned,
                    route=None,
                    cost_per_person=9999.0,
                    priority_score=neighborhood.priority,
                )
            )

        total_assigned = assigned_people
        total_unassigned = total_people - total_assigned

        average_travel = weighted_travel_sum / total_assigned if total_assigned > 0 else 0.0
        solve_time_ms = int((time.time() - started) * 1000)
        blocked_edges = sum(1 for edge in scenario.edges if edge.blocked)

        metrics = SolveMetrics(
            total_people=total_people,
            assigned_people=total_assigned,
            unassigned_people=total_unassigned,
            average_travel_minutes=round(average_travel, 2),
            max_route_risk=round(max_route_risk, 4),
            solve_time_ms=solve_time_ms,
            blocked_edges=blocked_edges,
            used_shelter_capacity=dict(sorted(used_shelter_capacity.items())),
        )

        assignments.sort(
            key=lambda item: (
                item.shelter_id == "UNASSIGNED",
                -item.priority_score,
                item.cost_per_person,
            )
        )

        return SolveResponse(
            scenario_name=scenario.name,
            assignments=assignments,
            metrics=metrics,
        )
