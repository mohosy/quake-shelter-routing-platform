# Quake Shelter Routing Platform

An advanced earthquake-response decision system that routes displaced residents (including people experiencing homelessness) to safer shelters in real time.

## Why this is interesting

During a major earthquake, roads can fail and shelter capacities shift quickly. This project solves a multi-objective operations problem:
- route people through damaged road networks
- assign people to shelters with finite capacity
- account for seismic shelter reliability
- prioritize accessibility constraints and high-priority populations
- re-plan repeatedly as aftershocks block roads

## Architecture

```mermaid
flowchart LR
    A["Scenario Input\n(nodes, roads, neighborhoods, shelters)"] --> B["Risk-Aware A*\nRoute candidates"]
    B --> C["Min-Cost Max-Flow\nCapacity assignment"]
    C --> D["Assignment + Route Plan"]
    D --> E["Aftershock Simulator\nDynamic re-planning"]
    E --> F["FastAPI Endpoints + CLI"]
```

## Core capabilities

- `POST /v1/scenarios/solve`
  - Solves one earthquake response scenario
  - Uses risk-aware A* for travel paths
  - Uses min-cost max-flow to allocate people to shelters under capacity constraints

- `POST /v1/scenarios/simulate-aftershocks`
  - Applies a sequence of aftershocks
  - Blocks roads probabilistically based on road fragility and quake magnitude
  - Re-runs optimization after each event

- `GET /v1/scenarios/sample`
  - Returns a realistic sample scenario to test instantly

## Tech stack

- Python 3.9+
- FastAPI
- Pydantic v2
- Custom graph + optimization algorithms (no heavy solver dependency)
- Pytest + Ruff + MyPy + GitHub Actions CI

## Quickstart

```bash
python3 -m pip install -e '.[dev]'
python3 -m uvicorn quake_router.api.main:app --reload --port 8001
```

Open docs at:
- [http://localhost:8001/docs](http://localhost:8001/docs)

## CLI

Print sample scenario:

```bash
quake-router sample-json --output sample.json
```

Solve a scenario file:

```bash
quake-router solve --input sample.json --output solved.json
```

Run aftershock simulation:

```bash
quake-router simulate --input sample.json --magnitudes 5.8,6.2,6.7 --seed 7 --output sim.json
```

## Testing and quality checks

```bash
python3 -m ruff check src tests
python3 -m mypy src
python3 -m pytest
```

## Important note

This project is a technical prototype for planning support. Real disaster response requires integration with official emergency operations, verified GIS feeds, and field incident command protocols.
