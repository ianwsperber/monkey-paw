"""Three different questions: what changes, what gets missed, what moves after research?"""

import math
from collections import defaultdict

from core import batches, cuts, describe, exact, normalized, probability, require, words

LISTS = 36
IDEAS = 24


def sample(t):
    """Never feed the recall cohort to discovery or forecast workers."""

    def validate(r):
        ideas = r["ideas"]
        require(
            isinstance(ideas, list)
            and len(ideas) == IDEAS
            and len(set(map(normalized, ideas))) == IDEAS,
            "Return distinct ideas",
        )
        for idea in ideas:
            words(idea)

    rows = t.wave(
        (
            f"recall-{i // 2}",
            i % 2,
            f"Unaided recall. List {IDEAS} distinct consequences that occur to you, in order, each a concise specific outcome. No odds, explanations or headings. "
            + 'Return {"ideas":["one observable outcome"]}.',
            None,
            validate,
        )
        for i in range(LISTS)
    )
    return t.save("recall", [row["ideas"] for row in rows])


def recall_bits(hits, total):
    return -math.log2((hits + 0.5) / (total + 1))


def cold(t, tests, prefix):
    """Prompted priors use only the opening and anonymous binary tests."""
    aliases = t.blind(tests, "cold")
    groups = list(batches(aliases))

    def jobs(n, chunk):
        def check(r):
            exact(r["prior"], chunk)
            for v in r["prior"].values():
                probability(v)

        task = 'Give your unaided probability under the opening for each exact test, using only your existing knowledge. No new research. Use fractions from 0 to 1. Return {"prior":{"x0":0.32}}.'
        return [
            (
                prefix + "prior-" + str(n),
                seat,
                task,
                {i: describe(tests[k]) for i, k in chunk.items()},
                check,
            )
            for seat in range(2)
        ]

    out = defaultdict(list)
    for r in t.wave(j for n, b in groups for j in jobs(n, b)):
        for i, v in r["prior"].items():
            out[aliases[i]].append(v)
    return t.save(prefix + "priors", dict(out))


def match(t, tests, lists):
    """Two independent coders must cite the same list for a consensus hit."""
    aliases = t.blind(tests, "match-recall")
    groups = list(batches(aliases, 20))

    def jobs(n, chunk, start):
        def check(r):
            exact(r["hits"], chunk)
            for hits in r["hits"].values():
                require(isinstance(hits, dict), "Cite a single idea per matching list")
                for key, v in hits.items():
                    require(
                        key in packet and type(v) is int and 1 <= v <= len(packet[key]),
                        "Unknown idea or list",
                    )

        packet = {
            f"l{i}": ideas for i, ideas in enumerate(lists[start : start + 12], start)
        }
        task = 'Match each anonymous test to the unaided lists. Credit a list only for a specific lead for that outcome or mechanism. A generic subject, related driver alone or different actor does not qualify. Ignore small deadline or threshold differences. Cite one best idea number (1-based) for each matching list. Use {} for a miss. Return {"hits":{"x0":{"l0":4},"x1":{}}} covering all tests.'
        data = dict(
            tests={x: describe(tests[k]) for x, k in chunk.items()}, lists=packet
        )
        return [
            (f"code-recall-{n}-{start}", seat, task, data, check) for seat in range(2)
        ]

    out = {k: [{}, {}] for k in tests}
    for j, r in enumerate(
        t.wave(
            job
            for n, b in groups
            for start in range(0, len(lists), 12)
            for job in jobs(n, b, start)
        )
    ):
        for i, v in r["hits"].items():
            out[aliases[i]][j % 2].update(v)
    return t.save("recall-matches", out)


def shared(shifts):
    return (
        math.copysign(min(map(abs, shifts)), shifts[0])
        if shifts[0] * shifts[1] > 0
        else 0.0
    )


def divergence(a, b):
    """Jensen-Shannon divergence in bits, including zero and one."""

    def entropy(p):
        return -sum(v * math.log2(v) for v in (p, 1 - p) if v > 0)

    return max(0, entropy((a + b) / 2) - (entropy(a) + entropy(b)) / 2)


def contrast(a, b):
    probability(a)
    probability(b)
    return dict(change_pp=100 * (a - b), multiple=a / b if b else None)


def arm(ends, mass):
    # Waiting time from the opening capped at the horizon, in calendar days.
    require(
        len(ends) == len(mass)
        and all(x >= 0 and math.isfinite(x) for x in mass)
        and sum(mass) <= 1 + 1e-9,
        "Bad first-occurrence mass",
    )
    p = min(1, math.fsum(mass))
    left = [1] + [x + 1 for x in ends[:-1]]
    miss = 1 - p
    lo, hi = [
        sum(x * w for x, w in zip(xs, mass)) + miss * (ends[-1] + 1)
        for xs in (left, ends)
    ]
    curve = [min(1, math.fsum(mass[: i + 1])) for i in range(len(ends))]
    return dict(
        cdf=curve,
        miss=miss,
        wait=(lo + hi) / 2 - 1,
        low=lo - 1,
        high=hi - 1,
        conditional=math.fsum((l + h) * m / 2 for l, h, m in zip(left, ends, mass)) / p
        if p
        else None,
        median=next(([l, h] for l, h, x in zip(left, ends, curve) if x >= 0.5), None),
    )


def displacement(ends, event, base):
    """Bounds include all placements inside each interval. No pairing assumption."""
    require(
        ends and all(x < y for x, y in zip([0] + ends, ends)),
        "Non-increasing interval ends",
    )
    a, b = arm(ends, event), arm(ends, base)

    def later(x, y):
        # Minimum excess attained in Y. For the upper bound even a tie
        # inside a multi-day interval may conceal distinct dates.
        lower = max([0.0] + [v - u for u, v in zip(x["cdf"], y["cdf"])])
        unavoidable = y["miss"]
        prev = 0
        for start, day, u, v in zip([0] + ends, ends, x["cdf"], y["cdf"]):
            unavoidable = max(unavoidable, u - (prev if day == start + 1 else v))
            prev = v
        return [lower, max(lower, 1 - unavoidable)]

    # Split the restricted mean difference symmetrically between changing
    # success rates and changing dates among successes, with no reference arm.
    speed = incidence = None
    if a["conditional"] is not None and b["conditional"] is not None:
        speed = (1 - (a["miss"] + b["miss"]) / 2) * (
            a["conditional"] - b["conditional"]
        )
        incidence = (a["miss"] - b["miss"]) * (
            ends[-1] + 1 - (a["conditional"] + b["conditional"]) / 2
        )
        require(
            math.isclose(speed + incidence, a["wait"] - b["wait"], abs_tol=1e-8),
            "Timing decomposition mismatch",
        )
    return dict(
        speed_days=speed,
        incidence_days=incidence,
        ends=ends,
        scenario=a,
        alternative=b,
        days=a["wait"] - b["wait"],
        low=a["low"] - b["high"],
        high=a["high"] - b["low"],
        later=later(a, b),
        earlier=later(b, a),
        conditional_days=a["conditional"] - b["conditional"]
        if a["conditional"] is not None and b["conditional"] is not None
        else None,
    )


def clocks(v):
    if v["kind"] != "by":
        return None
    ends = cuts(v["end"])
    mass = []
    for key, weight in [("yes", "first"), ("base", "base_first")]:
        combined = [0.0] * len(ends)
        for r in v["providers"]:
            if r[key] == 0:
                continue
            if r[weight] is None:
                return None
            for j, w in enumerate(r[weight]):
                combined[j] += r[key] * w / sum(r[weight]) / 2
        mass.append(combined)
    d = displacement(ends, *mass)
    require(
        math.isclose(d["scenario"]["cdf"][-1], v["p"], abs_tol=1e-9)
        and math.isclose(d["alternative"]["cdf"][-1], v["alternative"], abs_tol=1e-9),
        "Inconsistent timing and marginals",
    )
    return d


def summarize(row, priors, matches, total, group, flag, clock):
    a, b = row["p"], row["alternative"]
    require(
        len(priors) == len(matches) == len(row["providers"]) == 2, "Missing forecaster"
    )
    prior = sum(priors) / 2
    hits = len(matches[0].keys() & matches[1].keys())
    either = len(matches[0].keys() | matches[1].keys())
    shifts = [100 * (r["yes"] - r["base"]) for r in row["providers"]]
    return dict(
        **describe(row),
        group=group,
        p=a,
        alternative=b,
        **contrast(a, b),
        prior=prior,
        revision_pp=100 * (a - prior),
        revision_bits=divergence(a, prior),
        discovery_bits=recall_bits(hits, total),
        hits=hits,
        either=either,
        lists=total,
        seat_pp=shifts,
        shared_pp=shared(shifts),
        opposite=shifts[0] * shifts[1] < 0,
        comparison=flag,
        timing=clock,
        missing_timing=[
            v.get("timing_limit") for v in row["providers"] if v.get("timing_limit")
        ],
    )


def panel_questions(t, p):
    tests = {f"t{i}": q for i, q in enumerate(p["targets"])}
    tests.update({f"s{i}": q for i, q in enumerate(p["signals"])})
    for label, test in (("narrow", p["states"][0]), ("broad", p["broad"])):
        for day in t.days:
            tests[f"{label}-{day}"] = dict(
                test=test + " " + p["resolution"], kind="by", start=1, end=day
            )
    return tests


def decisions(t, p, paths):
    out = {}
    for count, label, test in ((1, "narrow", p["states"][0]), (2, "broad", p["broad"])):
        for n, day in enumerate(t.days):
            key = f"{label}-{day}"
            ends = t.days[: n + 1]
            rows = [
                dict(
                    yes=sum(m["days"][str(day)][:count]),
                    base=sum(m["base_days"][str(day)][:count]),
                )
                for m in paths["models"]
            ]
            mass = []
            for field in ("days", "base_days"):
                curve = [
                    sum(sum(m[field][str(d)][:count]) for m in paths["models"]) / 2
                    for d in ends
                ]
                mass.append([max(0, x - y) for x, y in zip(curve, [0] + curve)])
            out[key] = dict(
                test=test + " " + p["resolution"],
                kind="by",
                start=1,
                end=day,
                p=sum(r["yes"] for r in rows) / 2,
                alternative=sum(r["base"] for r in rows) / 2,
                providers=rows,
                timing=displacement(ends, *mass),
            )
    return out


def compare(t, p, paths, prices, ratings, lists, matched=None):
    from core import read

    groups = {
        "outcome": prices,
        "endpoint": read(t.root / "endpoint-prices.json"),
        "signal": read(t.root / "signal-prices.json"),
        "decision": decisions(t, p, paths),
    }
    rows = {k: v for g in groups.values() for k, v in g.items()}
    require(len(rows) == sum(map(len, groups.values())), "Duplicate effect IDs")
    priors = read(t.root / "initial-priors.json")
    if any(k.startswith("gap-") for k in prices):
        priors.update(read(t.root / "extension-priors.json"))
    exact(priors, rows)
    t.save("priors", priors)
    if matched is None:
        matches = match(t, rows, lists)
    else:
        exact(matched, rows)
        matches = t.save("recall-matches", matched)
    result = {}
    for group, items in groups.items():
        for k, v in items.items():
            flags = [r.get("comparison", "check") for r in v["providers"]]
            flag = (
                "comparable"
                if set(flags) == {"comparable"}
                else ("definition" if "definition" in flags else "check")
            )
            item = summarize(
                v,
                priors[k],
                matches[k],
                len(lists),
                group,
                flag,
                v["timing"] if group == "decision" else clocks(v),
            )
            item.update(
                pivotal=ratings[k]["pivotal"] if k in ratings else group != "signal",
                usable=ratings[k]["usable"] if k in ratings else True,
                family=ratings[k]["family"] if k in ratings else k,
            )
            result[k] = item
    return t.save("effects", result)


def shortlist(rows):
    # Avoid inflating the count with duplicate wordings or outcomes settled by the premise.
    eligible = [
        (k, v)
        for k, v in rows.items()
        if v["usable"] and v["comparison"] == "comparable" and v["group"] == "outcome"
    ]

    def pick(score):
        seen = set()
        for k, v in sorted(eligible, key=lambda pair: score(pair[1]), reverse=True):
            if v["family"] not in seen and score(v) > 0:
                seen.add(v["family"])
                yield k

    return dict(
        largest=list(pick(lambda v: abs(v["change_pp"]))),
        overlooked=list(pick(lambda v: abs(v["shared_pp"]) if not v["either"] else 0)),
        revised=list(pick(lambda v: v["revision_bits"])),
        timing=list(pick(lambda v: abs(v["timing"]["days"]) if v["timing"] else 0)),
    )
