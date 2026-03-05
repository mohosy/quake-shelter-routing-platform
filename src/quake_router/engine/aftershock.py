import random

from quake_router.engine.optimizer import ShelterRoutingOptimizer
from quake_router.models.schemas import (
    AftershockSimulationRequest,
    AftershockSimulationResponse,
    AftershockStepResult,
    ScenarioInput,
)


def apply_aftershock(
    scenario: ScenarioInput,
    magnitude: float,
    rng: random.Random,
) -> tuple[ScenarioInput, list[str]]:
    updated = scenario.model_copy(deep=True)
    newly_blocked: list[str] = []

    normalized = max(0.0, min(1.6, magnitude / 8.0))

    for edge in updated.edges:
        if edge.blocked:
            continue

        block_probability = min(0.97, edge.damage_risk * normalized * 1.35)
        if rng.random() < block_probability:
            edge.blocked = True
            newly_blocked.append(edge.id)

        edge.damage_risk = min(1.0, edge.damage_risk + max(0.0, magnitude - 5.0) * 0.02)

    return updated, newly_blocked


class AftershockSimulator:
    def __init__(self, optimizer: ShelterRoutingOptimizer) -> None:
        self.optimizer = optimizer

    def simulate(self, request: AftershockSimulationRequest) -> AftershockSimulationResponse:
        rng = random.Random(request.seed)
        scenario_state = request.scenario.model_copy(deep=True)

        results: list[AftershockStepResult] = []

        for idx, magnitude in enumerate(request.magnitudes, start=1):
            scenario_state, newly_blocked = apply_aftershock(scenario_state, magnitude, rng)
            solved = self.optimizer.solve(scenario_state)
            results.append(
                AftershockStepResult(
                    event_index=idx,
                    magnitude=magnitude,
                    newly_blocked_edges=sorted(newly_blocked),
                    solve=solved,
                )
            )

        return AftershockSimulationResponse(
            scenario_name=request.scenario.name,
            results=results,
        )
