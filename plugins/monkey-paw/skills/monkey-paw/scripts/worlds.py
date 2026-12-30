"""Sequential, interval-censored first events. Graph order is never a clock."""

import math
from collections import defaultdict
from copy import deepcopy
from graphlib import TopologicalSorter
from hashlib import sha256

import numpy as np
from paw import read, require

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
        if x["p"] > y["p"]:
            # Reviewed nested endpoints pool at the midpoint. Raw prices stay visible.
            pooled = (x["p"] + y["p"]) / 2
            set_curve(x, np.minimum(cdf(x), pooled))
            hi[-1] = pooled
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
    return checks


def run(root, prices, links, book, live):
    """Reproduce strict temporal constraints and retain the raw simulation."""
    from team import freeze

    for tag in ["requires", "excludes", "same"]:
        require(
            all(a in prices and b in prices and a != b for a, b in book[tag]),
            "Invalid constraint",
        )
    require(
        all(
            i in prices and type(d) is int and d >= 1
            for i, d in book["earliest"].items()
        ),
        "Invalid onset",
    )
    if (root / "audit.json").exists():
        require(
            read(root / "audit.json")["rules"] == book,
            "Frozen simulation rules changed",
        )
    edges = [e for e in links if e["keep"]]
    revised, edits = project(prices, book)
    audit = dict(n=N, seed=SEED, edits=edits, rules=book)
    for mode in ("raw", "reviewed"):
        target = root / (mode + ".npz")
        if live and (not target.exists() or not (root / "audit.json").exists()):
            hits, stats, _ = simulate(
                prices if mode == "raw" else revised,
                edges,
                "strict",
                {},
                book=None if mode == "raw" else book,
            )
            np.savez_compressed(target, **hits)
        else:
            with np.load(target, allow_pickle=False) as data:
                hits = dict(data)
            stats = None
        require(
            set(hits) == set(prices) and all(x.shape == (N,) for x in hits.values()),
            "Incomplete simulation",
        )
        audit[mode] = dict(
            checks=violations(hits, book),
            sha256=sha256(target.read_bytes()).hexdigest(),
        )
        if mode == "reviewed":
            require(
                not any(row[-1] for row in audit[mode]["checks"]),
                "Inconsistent reviewed histories",
            )
            audit["edges"] = (
                stats if stats is not None else read(root / "audit.json")["edges"]
            )
            require(
                all(not x["premature"] for x in audit["edges"]), "Premature influence"
            )
    return freeze(root / "audit.json", audit)
