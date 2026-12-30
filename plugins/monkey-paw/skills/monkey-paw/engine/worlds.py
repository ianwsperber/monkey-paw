"""Sequential, interval-censored first events. Graph order is never a clock."""

import math
from collections import defaultdict
from copy import deepcopy
from graphlib import TopologicalSorter
from hashlib import sha256

import numpy as np
from core import require

NEVER = 32767
N = 100000
SEED = 23017
POLICIES = ["independent", "end", "lag", "strict"]


def windows(q):
    require(
        len(q["ends"]) == len(q["mass"])
        and q["ends"][-1] == q["end"]
        and math.isclose(sum(q["mass"]), q["p"]),
        "Invalid clock",
    )
    prev = 0
    total = 0
    for d, m in zip(q["ends"], q["mass"]):
        require(prev < d < NEVER and m >= 0, "Bad interval")
        start = prev + 1 if q["kind"] == "by" else q["start"]
        total += m
        if m > 0:
            yield start, d, total
        prev = d


def cutoff(policy, lo, hi, delay):
    if policy == "end":
        return hi - 1
    if policy == "lag":
        return hi - delay
    if policy == "strict":
        return lo - delay
    raise ValueError(policy)


def choose(scores, count):
    if count == 0:
        return np.zeros(len(scores), bool), None
    if count == len(scores):
        return np.ones(len(scores), bool), None
    limit = float(np.partition(scores, len(scores) - count)[-count])
    return scores >= limit, limit


def schedule(qs):
    return sorted(
        (end, i, lo, total) for i, q in qs.items() for lo, end, total in windows(q)
    )


def simulate(qs, edges, policy, contexts, n=N, seed=SEED, book=None):
    # All policies share one independent noise stream and one schedule.
    needs = defaultdict(list)
    excludes = defaultdict(list)
    if book:
        for a, b in book["requires"] + book["same"]:
            needs[a].append(b)
        for a, b in book["excludes"]:
            excludes[a].append(b)
            excludes[b].append(a)
    ordering = TopologicalSorter({i: needs[i] for i in qs})
    rank = {i: j for j, i in enumerate(ordering.static_order())}
    hits = {i: np.full(n, NEVER, dtype=np.int16) for i in qs}
    incoming = defaultdict(list)
    stats = []
    for e in edges:
        a, b = e["source"], e["target"]
        require(
            e["lag"] >= 1
            and e["factor"] > 0
            and a != b
            and b in hits
            and (a in hits or a in contexts),
            "Invalid causal edge",
        )
        record = {"source": a, "target": b, "uses": 0, "premature": 0}
        stats.append(record)
        if policy != "independent":
            incoming[b].append((e, record))
    audit = []
    for hi, i, lo, total in sorted(schedule(qs), key=lambda x: (x[0], rank[x[1]])):
        rng = np.random.default_rng(
            [seed, hi, int(sha256(i.encode()).hexdigest()[:8], 16)]
        )
        risk = hits[i] == NEVER
        prior = n - int(risk.sum())
        for b in needs[i]:
            risk &= hits[b] <= hi
        for b in excludes[i]:
            risk &= hits[b] == NEVER
        scores = rng.logistic(size=n)
        for edge, record in incoming[i]:
            a = edge["source"]
            source = hits[a] if a in hits else contexts[a]
            lag = edge["lag"]
            bound = cutoff(policy, lo, hi, lag)
            if bound < 1:
                continue
            active = risk & (source <= bound)
            count = int(active.sum())
            if not count:
                continue
            premature = int(np.count_nonzero(active & (source > lo - lag)))
            record["uses"] += count
            record["premature"] += premature
            scores[active] += math.log(edge["factor"])
        count = round(n * total) - prior
        require(
            0 <= count <= int(risk.sum()),
            "Invalid quota " + i + str((hi, count, int(risk.sum()))),
        )
        pick, threshold = choose(scores[risk], count)
        hits[i][np.flatnonzero(risk)[pick]] = hi
        require(np.count_nonzero(hits[i] != NEVER) == round(n * total), "Clock drift")
        audit.append(
            {
                "id": i,
                "first": lo,
                "end": hi,
                "risk": int(risk.sum()),
                "new": count,
                "threshold": threshold,
            }
        )
    return hits, stats, audit


def cdf(q):
    return np.cumsum(q["mass"])


def set_curve(q, v):
    require(
        all(0 <= p <= 1 for p in v) and np.all(np.diff(v) >= 0),
        "Invalid CDF",
    )
    q["mass"] = np.diff(v, prepend=0.0).tolist()
    q["p"] = float(v[-1])


def project(qs, book):
    result = deepcopy(qs)
    # Published reconciliation scales BOTH complete curves before any projection.
    for a, b in book["requires"]:
        x, y = result[a], result[b]
        if x["p"] > y["p"]:
            midpoint = (x["p"] + y["p"]) / 2
            for q in (x, y):
                require(q["p"] > 0, "Impossible prerequisite needs review")
                set_curve(q, cdf(q) * midpoint / q["p"])
    for a, b in book["same"]:
        x, y = result[a], result[b]
        require(x["ends"] == y["ends"], "Unaligned equality")
        pooled = (cdf(x) + cdf(y)) / 2
        set_curve(x, pooled)
        set_curve(y, pooled)
    for i, d in book["earliest"].items():
        x = result[i]
        require(d <= x["end"], "Impossible earliest day")
        set_curve(x, [v if t >= d else 0 for t, v in zip(x["ends"], cdf(x))])
    for a, b in book["requires"]:
        x, y = result[a], result[b]
        hi = cdf(y)
        require(x["p"] <= y["p"] + 1e-10, "Incompatible nested endpoints")
        # A broad event must have resolved by the narrow checkpoint.
        for t, p in zip(x["ends"], cdf(x)):
            if not p:
                continue
            j = np.searchsorted(y["ends"], t, side="right") - 1
            require(j >= 0, "Need a finer grid")
            hi[j:] = np.maximum(hi[j:], p)
        set_curve(y, hi)
    edits = []
    for i, x in result.items():
        for day, a, b in zip(x["ends"], cdf(qs[i]), cdf(x)):
            if abs(a - b) > 1e-10:
                edits.append(
                    {
                        "id": i,
                        "day": day,
                        "before": float(a),
                        "after": float(b),
                        "endpoint": day == x["end"],
                    }
                )
    return result, edits


def violations(hits, book):
    checks = []
    for tag in ["requires", "same", "excludes"]:
        for a, b in book[tag]:
            x, y = hits[a], hits[b]
            mask = {
                "requires": x < y,
                "same": x != y,
                "excludes": (x < NEVER) & (y < NEVER),
            }[tag]
            checks.append((tag, a, b, int(mask.sum())))
    for i, d in book["earliest"].items():
        checks.append(("earliest", i, d, int((hits[i] < d).sum())))
    for b, parts in book.get("totals", {}).items():
        for a in parts:
            checks.append(
                ("requires", a, b, int(((hits[a] < NEVER) & (hits[b] == NEVER)).sum()))
            )
    return checks


def couple(qs, hits, book, stats):
    """An unconnected terminal aggregate can subsume earlier events without happening early."""
    active = {r[k] for r in stats if r["uses"] for k in ("source", "target")}
    index = {k: i for i, k in enumerate(qs)}
    for b, parts in book.get("totals", {}).items():
        require(
            parts and b not in active and len(qs[b]["ends"]) == 1,
            "Total must be an isolated terminal measure",
        )
        must = hits[parts[0]] < NEVER
        add = must & (hits[b] == NEVER)
        spare = np.flatnonzero(~must & (hits[b] != NEVER))
        require(len(spare) >= int(add.sum()), "Incompatible total")
        hits[b][
            np.random.default_rng(SEED + index[b]).choice(
                spare, size=add.sum(), replace=False
            )
        ] = NEVER
        hits[b][add] = qs[b]["end"]
        for a in parts[1:]:
            require(a not in active, "Additional subsets must be isolated")
            move = (hits[a] < NEVER) & (hits[b] == NEVER)
            pool = np.flatnonzero((hits[a] == NEVER) & (hits[b] < NEVER))
            require(len(pool) >= int(move.sum()), "Incompatible total")
            hits[a][
                np.random.default_rng(SEED + index[a]).choice(
                    pool, size=move.sum(), replace=False
                )
            ] = hits[a][move]
            hits[a][move] = NEVER


def calculate(prices, edges, book):
    raw, initial, _ = simulate(prices, edges, "strict", {})
    revised, edits = project(prices, book)
    hits, stats, _ = simulate(revised, edges, "strict", {}, book=book)
    couple(revised, hits, book, stats)
    for clocks, rows in ((prices, raw), (revised, hits)):
        for key, q in clocks.items():
            for day, p in zip(q["ends"], cdf(q)):
                require(
                    abs((rows[key] <= day).mean() - p) < 0.5001 / N,
                    "Clock drift after projection " + key,
                )
    audit = dict(
        n=N,
        seed=SEED,
        edits=edits,
        rules=book,
        before=violations(raw, book),
        after=violations(hits, book),
        edges=stats,
    )
    require(not any(x[-1] for x in audit["after"]), "Unresolved consistency violation")
    require(not any(x["premature"] for x in initial + stats), "Premature influence")
    return raw, hits, audit
