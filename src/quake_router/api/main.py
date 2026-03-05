from fastapi import FastAPI

from quake_router.data.sample_scenario import build_sample_scenario
from quake_router.engine.aftershock import AftershockSimulator
from quake_router.engine.optimizer import ShelterRoutingOptimizer
from quake_router.models.schemas import (
    AftershockSimulationRequest,
    AftershockSimulationResponse,
    ScenarioInput,
    SolveResponse,
)

optimizer = ShelterRoutingOptimizer(risk_weight=2.2)
aftershock_simulator = AftershockSimulator(optimizer=optimizer)


app = FastAPI(
    title="Quake Shelter Routing Platform",
    description=(
        "Optimizes how displaced residents are routed to available shelters after an earthquake, "
        "balancing travel time, route risk, shelter capacity, and seismic reliability."
    ),
    version="0.1.0",
)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "quake-shelter-routing-platform"}


@app.get("/v1/scenarios/sample", response_model=ScenarioInput)
def get_sample_scenario() -> ScenarioInput:
    return build_sample_scenario()


@app.post("/v1/scenarios/solve", response_model=SolveResponse)
def solve_scenario(payload: ScenarioInput) -> SolveResponse:
    return optimizer.solve(payload)


@app.get("/v1/scenarios/sample/solve", response_model=SolveResponse)
def solve_sample_scenario() -> SolveResponse:
    return optimizer.solve(build_sample_scenario())


@app.post(
    "/v1/scenarios/simulate-aftershocks",
    response_model=AftershockSimulationResponse,
)
def simulate_aftershocks(payload: AftershockSimulationRequest) -> AftershockSimulationResponse:
    return aftershock_simulator.simulate(payload)
