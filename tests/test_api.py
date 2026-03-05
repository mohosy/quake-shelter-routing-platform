from fastapi.testclient import TestClient

from quake_router.api.main import app

client = TestClient(app)


def test_healthz() -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_sample_solve_and_aftershock_api() -> None:
    sample_response = client.get("/v1/scenarios/sample")
    assert sample_response.status_code == 200
    sample_payload = sample_response.json()

    solve_response = client.post("/v1/scenarios/solve", json=sample_payload)
    assert solve_response.status_code == 200
    solve_payload = solve_response.json()
    assert solve_payload["metrics"]["total_people"] > 0

    sim_response = client.post(
        "/v1/scenarios/simulate-aftershocks",
        json={"scenario": sample_payload, "magnitudes": [5.8, 6.4], "seed": 4},
    )
    assert sim_response.status_code == 200
    sim_payload = sim_response.json()
    assert len(sim_payload["results"]) == 2
