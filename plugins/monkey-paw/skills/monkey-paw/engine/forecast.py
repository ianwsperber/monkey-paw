"""Independent direct prices, timed distributions, repeated decisions and signal updates."""

import math

from core import (
    batches,
    combine,
    cuts,
    describe,
    exact,
    pool_paths,
    probability,
    reconcile_signals,
    require,
    words,
)


def price_test(r, tests, facts):
    exact(r["answers"], tests)
    for i, v in r["answers"].items():
        probability(v["yes"])
        probability(v["base"])
        words(v["why"])
        require(
            isinstance(v["sources"], list)
            and v["sources"]
            and set(v["sources"]) <= facts.keys(),
            "Supply actual evidence IDs",
        )
        require(
            v["comparison"] in ("comparable", "definition", "check"),
            "Classify the comparison",
        )
        require(
            v.get("timing_limit") is None or isinstance(v["timing_limit"], str),
            "Use text or null for timing_limit",
        )
        for field, prob in (("first", "yes"), ("base_first", "base")):
            weights = v[field]
            if isinstance(weights, dict):
                # A sparse map is easier to transcribe correctly on long horizons.
                allowed = {str(day) for day in tests[i]["ends"]}
                require(weights.keys() <= allowed, "Unknown interval end for " + i)
                weights = [weights.get(str(day), 0) for day in tests[i]["ends"]]
            if weights is None:
                if tests[i]["ends"] and v[prob] > 0:
                    words(v["timing_limit"])
                continue
            require(
                isinstance(weights, list)
                and len(weights) == len(tests[i]["ends"])
                and all(type(x) in (int, float) and 0 <= x <= 1e9 for x in weights)
                and sum(weights) > 0
                and v[prob] > 0,
                f"Expected {len(tests[i]['ends'])} nonnegative weights with positive sum for {i} {field}, or null for inapplicable timing",
            )


def direct(t, items, bg, prefix, partition=None):
    aliases = t.blind(items, "pricing")
    groups = list(batches(aliases))
    jobs = []

    def prepare(n, b):
        tests = {
            i: dict(
                **describe(items[k]),
                ends=cuts(items[k]["end"]) if items[k]["kind"] == "by" else [],
            )
            for i, k in b.items()
        }
        task = 'Estimate every exact binary test under the opening (yes) and alternative (base) on identical dates. Use fractions in [0,1]. Compare literally without forcing movement. Discuss base rates, drivers, evidence limitations and uncertainty. Include at least one relevant fact ID per test. Classify comparison as comparable for the identical observable, definition if either premise itself logically settles it, check if wording or scope prevents fair comparison. For cumulative by-tests give first for the opening AND base_first for the alternative. For each supply nonnegative weights on successive intervals ending at ends, CONDITIONAL on yes. Prefer an object keyed by interval end day (omit zero entries), or give an array in exact ends order. The engine normalizes them. Zero before feasible dates. Use null for an empty grid or zero probability. When actual timing cannot be estimated give null and explain in timing_limit. Preserve possible acceleration and reversal. Return {"answers":{"x0":{"yes":0.5,"base":0.4,"first":{"1":2,"7":4},"base_first":{"7":6},"timing_limit":null,"comparison":"comparable","sources":["f0"],"why":"specific reasoning"}}}.'
        for seat in range(2):
            jobs.append(
                (
                    prefix + f"price-{n}",
                    seat,
                    task,
                    dict(tests=tests, alternative=t.s["alternative"], background=bg),
                    lambda r: price_test(r, tests, bg["facts"]),
                )
            )
        future = {
            i: describe(items[k]) for i, k in b.items() if items[k]["end"] > t.day
        }
        if partition and future:

            def check(r):
                exact(r["given"], future)
                for v in r["given"].values():
                    require(isinstance(v, list) and len(v) == 4, "Need all four states")
                    for x in v:
                        probability(x)

            for seat in range(2):
                jobs.append(
                    (
                        prefix + f"conditional-{n}",
                        seat,
                        'Give probability fractions of every test under each of the four checkpoint states in order using the first applicable state. Include prior occurrences in cumulative outcomes. Do not infer causal effects. Return {"given":{"x0":[0.1,0.2,0.3,0.4]}}.',
                        dict(
                            day=t.day,
                            states=partition["states"],
                            resolution=partition["resolution"],
                            tests=future,
                            background=bg,
                        ),
                        check,
                    )
                )

    for n, b in groups:
        prepare(n, b)
    answers = iter(t.wave(jobs))
    prices = {}
    for _, b in groups:
        rows = [next(answers)["answers"] for _ in range(2)]
        if partition and any(items[k]["end"] > t.day for k in b.values()):
            panels = [next(answers)["given"] for _ in range(2)]
        for i, k in b.items():
            normalized = []
            for r in rows:
                v = dict(r[i])
                for field in ("first", "base_first"):
                    if isinstance(v[field], dict):
                        v[field] = [
                            v[field].get(str(day), 0) for day in cuts(items[k]["end"])
                        ]
                normalized.append(v)
            result = combine(normalized, items[k])
            if partition and items[k]["end"] > t.day:
                result["given_by_seat"] = [p[i] for p in panels]
                _, result["given"] = pool_paths(
                    partition["weights"], result["given_by_seat"]
                )
                result["implied"] = sum(
                    w * (v or 0) for w, v in zip(partition["shares"], result["given"])
                )
                result["gap_pp"] = 100 * (result["implied"] - result["p"])
            prices[k] = result
    return t.save(prefix + "prices", {k: prices[k] for k in items})


def path_check(r, days, target_ids):
    exact(r["days"], map(str, days))
    narrow = broad = 0
    for day in days:
        v = r["days"][str(day)]
        require(
            isinstance(v, list)
            and len(v) == 4
            and math.isclose(sum(map(probability, v)), 1, abs_tol=1e-8)
            and sum(v[:2]) <= 1,
            "Four probabilities must sum to one",
        )
        require(
            v[0] + 1e-12 >= narrow and sum(v[:2]) + 1e-12 >= broad,
            "Cumulative probabilities cannot decrease",
        )
        narrow, broad = v[0], sum(v[:2])
    if target_ids:
        path_check(dict(days=r["base_days"], given={}, why=r["why"]), days, [])
    exact(r["given"], target_ids)
    for v in r["given"].values():
        require(len(v) == 4, "Incomplete conditional table")
        for x in v:
            probability(x)
    words(r["why"])


def panel(t, p, bg):
    targets = {f"t{i}": v for i, v in enumerate(p["targets"])}
    signals = {f"s{i}": v for i, v in enumerate(p["signals"])}
    task = (
        f"""Forecast a four-state distribution at every supplied day for both the opening (days) and the matched alternative (base_days). Allow logical zeros, including when the alternative rules out a state. Apply monotonicity separately. Use the first applicable state, applying identical public resolution rules each time. The first and the first two combined are cumulative and MUST never decrease. Use fractions summing to 1. Also forecast every endpoint under the opening only, under EACH state at day {t.day} only, in order. Include events already observed when the test covers them. Consider delayed action after a quiet period, cessation, recurrence, incentives and uncertainty. This is association. """
        + 'Return {"days":{"DAY":[0.1,0.2,0.3,0.4]},"base_days":{"DAY":[0.1,0.2,0.3,0.4]},"given":{"t0":[0.1,0.2,0.3,0.4]},"why":"drivers and uncertainty"}.'
    )
    paths = t.pair(
        "paths",
        task,
        dict(
            days=t.days,
            alternative=t.s["alternative"],
            states=p["states"],
            resolution=p["resolution"],
            targets={k: describe(q) for k, q in targets.items()},
            background=bg,
        ),
        lambda r: path_check(r, t.days, targets),
    )
    weights = [m["days"][str(t.day)] for m in paths]
    shares = [sum(v) / 2 for v in zip(*weights)]
    panel_prices = direct(t, targets, bg, "endpoint-")
    sig_prices = direct(t, signals, bg, "signal-")
    comparisons = {}
    marginals = {}
    for k in targets:
        priors, conditional = pool_paths(weights, [m["given"][k] for m in paths])
        marginals[k] = priors
        comparisons[k] = dict(
            priors=priors,
            conditional=conditional,
            implied=sum(priors) / 2,
            direct=panel_prices[k]["p"],
            gap_pp=100 * (sum(priors) / 2 - panel_prices[k]["p"]),
        )
    for k in signals:
        marginals[k] = [r["yes"] for r in sig_prices[k]["providers"]]
    marginals["narrow"] = [r["days"][str(t.h)][0] for r in paths]
    marginals["broad"] = [sum(r["days"][str(t.h)][:2]) for r in paths]
    endpoints = dict(
        narrow=p["states"][0],
        broad=p["broad"],
        **{k: describe(q) for k, q in targets.items()},
    )

    def check(r):
        exact(r["signals"], signals)
        for row in r["signals"].values():
            exact(row, endpoints)
            for v in row.values():
                require(
                    type(v["ratio"]) in (int, float)
                    and math.isfinite(v["ratio"])
                    and v["ratio"] > 0,
                    "Invalid odds ratio",
                )
                words(v["why"])

    odds = t.pair(
        "signals",
        'Evaluate each signal separately. Give the odds ratio for each endpoint when the signal is observed versus absent. Narrow and broad cover the whole horizon. Allow reverse causation and overlapping windows. 1 means no association. Give a positive ratio, including values below 1 when warranted. Return {"signals":{"s0":{"narrow":{"ratio":1,"why":"explain the association"}}}} for every signal and target.',
        dict(
            signals={k: describe(q) for k, q in signals.items()},
            targets=endpoints,
            resolution=p["resolution"],
            background=bg,
        ),
        check,
    )
    updates = reconcile_signals(marginals, [r["signals"] for r in odds])
    for row in updates.values():
        for v in row.values():
            a = v["chance"]
            require(
                math.isclose(
                    a * (v["yes"] or 0) + (1 - a) * (v["no"] or 0),
                    v["prior"],
                    abs_tol=1e-10,
                ),
                "Signal update drift",
            )
    t.save("signals", updates)
    return t.save(
        "paths",
        dict(
            day=t.day,
            states=p["states"],
            resolution=p["resolution"],
            weights=weights,
            shares=shares,
            models=paths,
            comparisons=comparisons,
        ),
    )
