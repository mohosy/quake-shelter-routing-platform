from quake_router.data.sample_scenario import build_sample_scenario
from quake_router.engine.aftershock import AftershockSimulator
from quake_router.engine.optimizer import ShelterRoutingOptimizer
from quake_router.models.schemas import AftershockSimulationRequest


def test_aftershock_simulation_keeps_blocked_edges_monotonic() -> None:
    optimizer = ShelterRoutingOptimizer()
    simulator = AftershockSimulator(optimizer=optimizer)

    request = AftershockSimulationRequest(
        scenario=build_sample_scenario(),
        magnitudes=[5.9, 6.7],
        seed=9,
    )

    result = simulator.simulate(request)

    assert len(result.results) == 2
    first_blocked = result.results[0].solve.metrics.blocked_edges
    second_blocked = result.results[1].solve.metrics.blocked_edges
    assert second_blocked >= first_blocked
