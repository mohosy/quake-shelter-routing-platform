import argparse
import json
from pathlib import Path

from quake_router.data.sample_scenario import build_sample_scenario
from quake_router.engine.aftershock import AftershockSimulator
from quake_router.engine.optimizer import ShelterRoutingOptimizer
from quake_router.models.schemas import AftershockSimulationRequest, ScenarioInput


def parser() -> argparse.ArgumentParser:
    arg_parser = argparse.ArgumentParser(description="Quake shelter routing CLI")
    sub = arg_parser.add_subparsers(dest="command", required=True)

    sample = sub.add_parser("sample-json", help="Print sample scenario JSON")
    sample.add_argument("--output", help="Write to file path")

    solve = sub.add_parser("solve", help="Solve one scenario JSON file")
    solve.add_argument("--input", required=True, help="Input JSON file path")
    solve.add_argument("--output", help="Output JSON file path")

    simulate = sub.add_parser("simulate", help="Run aftershock simulation")
    simulate.add_argument("--input", required=True, help="Input JSON file path")
    simulate.add_argument("--magnitudes", required=True, help="Comma-separated list, e.g. 5.8,6.2")
    simulate.add_argument("--seed", type=int, default=42)
    simulate.add_argument("--output", help="Output JSON file path")

    return arg_parser


def _load_scenario(path: str) -> ScenarioInput:
    raw = json.loads(Path(path).read_text())
    return ScenarioInput.model_validate(raw)


def _write_or_print(payload: dict, output_path: str = "") -> None:
    serialized = json.dumps(payload, indent=2)
    if output_path:
        Path(output_path).write_text(serialized)
        print(f"Wrote {output_path}")
        return
    print(serialized)


def _parse_magnitudes(raw: str) -> list[float]:
    return [float(part.strip()) for part in raw.split(",") if part.strip()]


def main() -> None:
    args = parser().parse_args()
    optimizer = ShelterRoutingOptimizer(risk_weight=2.2)

    if args.command == "sample-json":
        sample = build_sample_scenario()
        _write_or_print(sample.model_dump(mode="json"), args.output or "")
        return

    if args.command == "solve":
        scenario = _load_scenario(args.input)
        solved = optimizer.solve(scenario)
        _write_or_print(solved.model_dump(mode="json"), args.output or "")
        return

    if args.command == "simulate":
        scenario = _load_scenario(args.input)
        magnitudes = _parse_magnitudes(args.magnitudes)
        simulator = AftershockSimulator(optimizer=optimizer)
        result = simulator.simulate(
            AftershockSimulationRequest(
                scenario=scenario,
                magnitudes=magnitudes,
                seed=args.seed,
            )
        )
        _write_or_print(result.model_dump(mode="json"), args.output or "")


if __name__ == "__main__":
    main()
