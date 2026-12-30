"""Score paired forecasts. Supply a directory with questions.json and answers.json."""

import argparse
import json
import math
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def validate(bank, answers, forecasts):
    if not bank or bank.keys() != answers.keys() or not forecasts:
        raise ValueError("Empty bank or mismatched case IDs")
    for name, report in forecasts.items():
        if report.keys() != bank.keys():
            raise ValueError("Unmatched cases for " + name)
        for case, data in bank.items():
            keys = data["questions"].keys()
            if not keys or keys != answers[case].keys() or keys != report[case].keys():
                raise ValueError("Unmatched tests for " + case)
            if not any(x["outcome"] is not None for x in answers[case].values()):
                raise ValueError("No resolved tests for " + case)
            for i, p in report[case].items():
                if type(p) not in (int, float) or not 0 <= p <= 1:
                    raise ValueError(f"Invalid probability {name} {case} {i}")
                y = answers[case][i]["outcome"]
                if y is not None and (type(y) is not int or y not in (0, 1)):
                    raise ValueError("Invalid outcome " + i)


def metrics(pairs):
    brier = mean((p - y) ** 2 for p, y in pairs)
    loss = mean(-math.log(min(0.999, max(0.001, p if y else 1 - p))) for p, y in pairs)
    return brier, loss


def evaluate(bank, answers, forecasts):
    validate(bank, answers, forecasts)
    for name, report in forecasts.items():
        results = []
        for key, estimates in report.items():
            pairs = [
                (p, answers[key][i]["outcome"])
                for i, p in estimates.items()
                if answers[key][i]["outcome"] is not None
            ]
            results.append(metrics(pairs))
            yield name, key, len(pairs), *results[-1]
        yield name, "equal-case mean", "", *(mean(x) for x in zip(*results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank", type=Path, default=HERE)
    parser.add_argument(
        "--predictions", type=Path, help="JSON map of case ID to test ID to probability"
    )
    args = parser.parse_args()
    bank = read(args.bank / "questions.json")
    answers = read(args.bank / "answers.json")
    runs = {}
    if args.bank.resolve() == HERE:
        for label in ["direct", "single_pivot", "two_pivots"]:
            runs[label] = {
                k: {i: v[label] for i, v in tests.items()}
                for k, tests in answers.items()
            }
    if args.predictions:
        runs["candidate"] = read(args.predictions)
    elif not runs:
        parser.error("Provide --predictions for a local bank")
    print("method,case,resolved,brier,log_loss")
    for m, c, n, b, loss in evaluate(bank, answers, runs):
        print(f"{m},{c},{n},{b:.6f},{loss:.6f}")


if __name__ == "__main__":
    main()
