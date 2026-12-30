"""Reproduce the v0.4 diagnostics, with no model or network access."""

import json
import math
import sys
from bisect import bisect_left
from pathlib import Path
from random import Random
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugins/monkey-paw/skills/monkey-paw/engine"))
from core import cuts
from effects import contrast, displacement, recall_bits


def uplift(rows):
    def ranking(panel, method):
        scores = {}
        for i, row in enumerate(rows):
            a, b = row[panel]
            p, q = [(x + y) / 200 for x, y in zip(a, b)]
            diff = contrast(p, q)
            if method == "ratio":
                if not diff["multiple"]:
                    continue
                score = abs(math.log2(diff["multiple"]))
            elif method == "absolute":
                score = abs(diff["change_pp"])
            else:
                d, e = a[0] - a[1], b[0] - b[1]
                score = min(abs(d), abs(e)) if d * e > 0 else 0
            scores[i] = score
        return sorted(scores, key=scores.get, reverse=True)

    report = {}
    for method in ["ratio", "absolute", "shared"]:
        a, b = [ranking(i, method) for i in range(2)]
        report[method] = {str(k): len(set(a[:k]) & set(b[:k])) for k in [5, 10, 20]}
    return report


def recall(rows):
    def loss(fn):
        return mean((fn(r) - r[-1] / 36) ** 2 for r in rows)

    return {
        str(n): dict(
            raw=loss(lambda r: r[j] / n),
            smoothed=loss(lambda r: 2 ** -recall_bits(r[j], n)),
            missed=sum(r[j] == 0 for r in rows),
            resurfaced=sum(r[j] == 0 and r[-1] > 0 for r in rows),
        )
        for j, n in enumerate([2, 12, 36, 52])
    }


def time_errors(h):
    # Generate distinct hit probabilities, seasonal bursts, both signs of shift,
    # and unobserved completions. Never use the estimator to generate labels.
    rng = Random(h)
    old = sorted({x for x in [1, 7, 30, 90, 180, 365, 730, h // 2, h] if x <= h})
    results = {key: [] for key in ("original", "refined", "hit_only")}
    for _ in range(150):
        dates = []
        for arm in range(2):
            center = rng.uniform(1, h)
            width = h * rng.uniform(0.01, 0.18)
            miss = rng.uniform(0, 0.75)
            dates.append(
                [
                    h + 1
                    if rng.random() < miss
                    else max(1, min(h, round(rng.gauss(center, width))))
                    for _ in range(200)
                ]
            )
        truth = mean(dates[0]) - mean(dates[1])
        for name, ends in [("original", old), ("refined", cuts(h))]:

            def mass(xs):
                count = [0] * len(ends)
                for x in xs:
                    if x <= h:
                        count[bisect_left(ends, x)] += 1
                return [v / len(xs) for v in count]

            estimate = displacement(ends, *map(mass, dates))
            assert estimate["low"] - 1e-8 <= truth <= estimate["high"] + 1e-8
            for key, op in [
                ("later", lambda x, y: x > y),
                ("earlier", lambda x, y: x < y),
            ]:
                lo, hi = estimate[key]
                assert lo - 1e-8 <= mean(op(x, y) for x, y in zip(*dates)) <= hi + 1e-8
            results[name].append(abs(truth - estimate["days"]))
        results["hit_only"].append(abs(truth - estimate["conditional_days"]))
    return {name: round(mean(xs), 3) for name, xs in results.items()}


def evaluate():
    data = json.loads((HERE / "effect-inputs.json").read_text())
    return dict(
        top_overlap=uplift(data["cuba"]),
        recall={k: recall(data[k]) for k in ["us", "tw"]},
        days_mae={str(h): time_errors(h) for h in [90, 365, 1096, 1826]},
    )


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
