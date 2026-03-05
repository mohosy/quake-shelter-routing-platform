# Architecture Deep Dive

## 1) Domain model

- **NeighborhoodDemand**: displaced populations requiring shelter placement.
- **Shelter**: capacity-constrained destination with seismic reliability characteristics.
- **RoadEdge**: transportation links with distance, speed, fragility, and blocked status.
- **ScenarioInput**: one full earthquake response state.

## 2) Route generation layer

For each neighborhood-shelter pair, the system computes a path using risk-aware A*:
- base travel term: estimated minutes
- risk term: edge fragility weighted by travel minutes
- blocked roads are hard-constrained out of the graph

Output: candidate route path + travel + risk metrics.

## 3) Allocation layer

Candidate routes are converted into an assignment network:
- source -> neighborhood nodes (`capacity = people`)
- neighborhood -> shelter nodes (`capacity = people`, `cost = route + risk + penalties`)
- shelter nodes -> sink (`capacity = available shelter slots`)

The min-cost max-flow solver then computes globally optimal placement under constraints.

## 4) Re-planning under aftershocks

The aftershock simulator updates edge blocked states by probability derived from:
- current edge fragility
- magnitude of aftershock

Then it re-runs optimization on the updated graph for each event in sequence.

## 5) Output signals

The API returns:
- neighborhood-to-shelter assignments
- route geometry as node/edge paths
- unassigned counts if capacity/graph limitations exist
- operational metrics (average travel time, blocked edges, utilization)
