"""Blind question ratings, temporal influence proposals and independent adjudication."""

import math
from collections import defaultdict

import worlds
from core import batches, describe, exact, require, test_key, words

RUBRIC = """Evaluate each binary test separately. Do not infer authorship or use hindsight. Return four digits per ID. Materiality 2 defining or pivotal, 1 consequential, 0 trivia. Timing 2 apt, 1 feasible but arbitrary, 0 impossible or substantively premature. Resolution 1 clear and verifiable, 0 ambiguous. Decision 1 identifiable actor chooses, 0 other outcome. For every zero timing give a reason under bad. Group equivalent observables despite dates, thresholds or polarity. Distinguish different actions and actors. Only disjoint groups of two or more. Return {"scores":{"x0":"2210"},"groups":[["x1","x2"]],"bad":{"x3":"reason"}}. Use empty array or object if none."""
EDGE = """Find strong direct links from source Yes to a later target occurrence. A by-test activates at first occurrence. Other measurements activate on their end day. A flow target must start after the lag. Allow feedback only through later events. Exclude shared causes alone, logic, redundancy and backward timing. Lag in whole days >=1. Odds factor must be 0.25, 0.5, 2 or 4. Return {"edges":[["source","target",1,2,"mechanism in one sentence"]]}. No quota. Prefer [] to weak links."""


def rating(r, ids):
    exact(r["scores"], ids)
    for i, v in r["scores"].items():
        require(
            isinstance(v, str)
            and len(v) == 4
            and all(c in opts for c, opts in zip(v, ("012", "012", "01", "01"))),
            "Invalid rating",
        )
        if v[1] == "0":
            words(r["bad"][i])
    used = set()
    for g in r["groups"]:
        require(
            len(g) >= 2
            and len(set(g)) == len(g)
            and set(g) <= set(ids)
            and not used.intersection(g),
            "Invalid duplicate group",
        )
        used.update(g)


def quality(t, items, prefix):
    # Same two blinded reviews per author. Break large additions into bounded messages.
    groups = [{k: v for k, v in items.items() if k.startswith(s + "-")} for s in "ab"]
    groups.append({k: v for k, v in items.items() if not k.startswith(("a-", "b-"))})
    jobs = []
    maps = []
    for j, g in enumerate(groups):
        for offset, chunk in batches(g, 40):
            for seat in range(2):
                ids = t.blind(chunk, f"ratings-{seat}-{j}")
                maps.append(ids)
                jobs.append(
                    (
                        f"{prefix}quality-{j}-{offset}",
                        seat,
                        RUBRIC,
                        {x: describe(items[k]) for x, k in ids.items()},
                        lambda r, m=ids: rating(r, m),
                    )
                )
    scores = defaultdict(list)
    family = {k: k for k in items}

    def merge(keys):
        labels = {family[k] for k in keys}
        for i, v in family.items():
            if v in labels:
                family[i] = min(labels)

    exact_groups = defaultdict(list)
    for k, q in items.items():
        exact_groups[test_key(q)].append(k)
    for g in exact_groups.values():
        if len(g) > 1:
            merge(g)
    for m, r in zip(maps, t.wave(jobs)):
        for x, code in r["scores"].items():
            scores[m[x]].append(code)
        for g in r["groups"]:
            merge([m[x] for x in g])
    result = {}
    for k, values in scores.items():
        require(len(values) == 2, "Both reviewers required")
        usable = all("0" not in v[:3] for v in values)
        result[k] = dict(
            scores=values,
            usable=usable,
            badTime=any(v[1] == "0" for v in values),
            apt=all(v[1] == "2" for v in values),
            defining=all(v[0] == "2" for v in values),
            pivotal=usable and all(v[0] == "2" for v in values),
            decision=all(v[3] == "1" for v in values),
            family=family[k],
        )
    exact(result, items)
    return t.save(prefix + "quality", result)


def unlinked(ids, edges):
    busy = {r[field] for r in edges if r["keep"] for field in ("source", "target")}
    return [i for i in ids if i not in busy]


def rules_valid(book, ids):
    for tag in ["requires", "same", "excludes"]:
        for a, b in book[tag]:
            require(a in ids and b in ids and a != b, "Unknown rule")
    for i, d in book["earliest"].items():
        require(
            i in ids and type(d) is int and 1 <= d <= ids[i]["end"], "Invalid earliest"
        )
    for b, parts in book["totals"].items():
        require(
            b in ids
            and parts
            and all(
                a in ids and b != a and ids[a]["end"] <= ids[b]["end"] for a in parts
            ),
            "Invalid terminal relationship",
        )


def logic(t, prefix, table, aliases, accepted, prices, edges):
    schema = '{"requires":[["x0","x1"]],"same":[],"excludes":[],"earliest":{"x1":1},"totals":{"x2":["x0"]}}'
    rule = "Identify strict implications A requires B by the time A happens, synchronized equality (aligned clocks only), mutual exclusions, earliest feasible days, or isolated terminal totals implied by subsets regardless of onset. Respect entity, threshold and dates. Never infer logic from correlation. Omit unsupported constraints. Use empty arrays or objects when needed. "
    reports = t.pair(
        prefix + "logic",
        rule + "Return " + schema,
        table,
        lambda r: rules_valid(r, table),
    )
    proposals = []
    for r in reports:
        for key in ("requires", "same", "excludes", "earliest", "totals"):
            for row in (
                list(map(list, r[key].items())) if isinstance(r[key], dict) else r[key]
            ):
                if [key, row] not in proposals:
                    proposals.append([key, row])
    candidates = {f"r{i}": row for i, row in enumerate(proposals)}

    # The case-specific choice of rules used to be hand-written. Make every choice traceable.
    def assemble(selected):
        book = dict(requires=[], same=[], excludes=[], earliest={}, totals={})
        for i, (tag, (a, b)) in candidates.items():
            if not selected[i]["keep"]:
                continue
            if tag == "earliest":
                book[tag][aliases[a]] = max(book[tag].get(aliases[a], 1), b)
            elif tag == "totals":
                book[tag].setdefault(aliases[a], []).extend(aliases[x] for x in b)
            else:
                book[tag].append([aliases[a], aliases[b]])
        return book

    def check(r):
        exact(r["decisions"], candidates)
        for v in r["decisions"].values():
            require(type(v["keep"]) is bool, "Expected boolean rule decision")
            words(v["why"])
        if any(v["keep"] for v in r["decisions"].values()):
            # Test the complete selection before freezing it. Infeasible rules
            # must be reconsidered, never quietly dropped from the simulation.
            worlds.calculate(
                prices, [e for e in edges if e["keep"]], assemble(r["decisions"])
            )

    selected = (
        t.call(
            prefix + "rules",
            0,
            rule
            + 'Adjudicate every proposal independently. Reject cycles, incompatible timings, same without aligned clocks, totals with active links or multiple observation intervals. Preserve explicit assumptions. Return {"decisions":{"r0":{"keep":true,"why":"specific justification"}}}.',
            dict(
                tests=table,
                clocks={
                    x: [prices[k]["p"], prices[k]["ends"]] for x, k in aliases.items()
                },
                proposals=candidates,
                links=accepted,
            ),
            check,
        )["decisions"]
        if candidates
        else {}
    )
    book = assemble(selected)
    t.save(
        prefix + "constraints",
        dict(proposals=candidates, decisions=selected, aliases=aliases, rules=book),
    )
    return book


def graph(t, items, prices, prefix):
    aliases = t.blind(items, "links")
    table = {x: describe(items[i]) for x, i in aliases.items()}
    proposals = {}
    for phase in ("propose", "gaps"):
        free = unlinked(table, proposals.values())
        gap = phase == "gaps"
        if gap:
            t.save(prefix + "unlinked", [aliases[i] for i in free])
        data = dict(tests=table, unlinked=free) if gap else table
        task = EDGE + (
            " Up to 20 links, EACH including at least one supplied unlinked ID. Consider both directions. If none, return empty edges."
            if gap
            else " Up to 26 links and at most two per target."
        )

        def valid(r):
            require(
                isinstance(r["edges"], list) and len(r["edges"]) <= (20 if gap else 26),
                "Too many edges",
            )
            counts = defaultdict(int)
            seen = set()
            for a, b, lag, f, why in r["edges"]:
                require(
                    a in table
                    and b in table
                    and a != b
                    and type(lag) is int
                    and lag >= 1
                    and f in (0.25, 0.5, 2, 4),
                    "Bad edge",
                )
                words(why)
                counts[b] += 1
                require(
                    (a, b) not in seen
                    and (
                        (gap and bool({a, b} & set(free)))
                        or (not gap and counts[b] <= 2)
                    ),
                    "Target the isolated IDs and respect limits",
                )
                seen.add((a, b))

        batch = defaultdict(list)
        for r in t.pair(prefix + phase, task, data, valid):
            for a, b, lag, f, why in r["edges"]:
                if (a, b) not in proposals:
                    batch[a, b].append((lag, f, why))
        pairs = {f"e{i}": list(pair) for i, pair in enumerate(batch)}

        def vote(r):
            exact(r["votes"], pairs)
            require(set(r["votes"].values()) <= set("+-X"), "Invalid direction")

        reviewers = t.pair(
            prefix + ("audit-gaps" if gap else "judge"),
            'Judge each pair independently. Use + for credible direct increase, - for reduction or X for impossible timing, common cause, redundancy, logical implication or insufficient basis. Allow early by-events. Return {"votes":{"e0":"+"}}. Empty pairs need empty votes.',
            dict(pairs=pairs, tests=table),
            vote,
        )
        for key, (a, b) in pairs.items():
            votes = [r["votes"][key] for r in reviewers]
            noms = batch[a, b]
            keep = len(set(votes + ["+" if f > 1 else "-" for _, f, _ in noms])) == 1
            proposals[a, b] = dict(
                source=a,
                target=b,
                lag=max(x[0] for x in noms),
                factor=math.prod(x[1] for x in noms) ** (1 / len(noms)),
                votes=votes,
                nominations=noms,
                keep=keep,
                phase=phase,
            )
    edges = [
        dict(v, source=aliases[a], target=aliases[b]) for (a, b), v in proposals.items()
    ]
    book = logic(
        t,
        prefix,
        table,
        aliases,
        [list(k) for k, v in proposals.items() if v["keep"]],
        prices,
        edges,
    )
    return t.save(prefix + "network", edges), book
