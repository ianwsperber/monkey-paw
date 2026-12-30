"""Natural-unit outcome contracts. Keep measurements distinct from event probabilities."""

import math

from core import batches, describe, exact, normalized, require, text, words


def design(t, items, bg):
    aliases = t.blind(items, "measurements")
    focuses = {f"f{i}": s for i, s in enumerate(t.s["focus"])}

    def validate(r):
        require(isinstance(r["measures"], list), "List the measurements")
        seen = set()
        for m in r["measures"]:
            require(
                m["id"] in aliases and text(m["unit"]),
                "Use an existing test and physical unit",
            )
            words(m["quantity"])
            key = (m["id"], normalized(m["quantity"]))
            require(key not in seen, "Duplicate quantity")
            seen.add(key)
        exact(r["focus"], focuses)
        for row in r["focus"].values():
            words(row["reason"])
            require(
                isinstance(row["tests"], list)
                and row["tests"]
                and set(row["tests"]) <= aliases.keys(),
                "Link each focus to its observable tests",
            )
            require(
                row["mode"] in ("quantity", "timing", "binary", "unavailable"),
                "Specify the focus measurement type",
            )
            if row["mode"] == "quantity":
                require(
                    any(m["id"] in row["tests"] for m in r["measures"]),
                    "Missing quantity measurement",
                )
            if row["mode"] == "timing":
                require(
                    any(items[aliases[x]]["kind"] == "by" for x in row["tests"]),
                    "Link timing to a by-test",
                )

    response = t.call(
        "measurements",
        0,
        'Identify comparable quantities for every material measurable outcome. Use the referenced test population and observation window. Specify exact denominators and units, including what a zero means. Avoid numerical proxies for purely binary events. For timing, link to actual cumulative milestones. The engine calculates time shifts separately. Account for each focus, linking all relevant IDs. Use mode quantity, timing, binary or unavailable with a reason. Include all useful measures or [] if none. No odds or predictions. Return {"measures":[{"id":"x0","quantity":"precisely defined level","unit":"tonnes"}],"focus":{"f0":{"mode":"quantity","tests":["x0"],"reason":"observed quantity with scope"}}}.',
        dict(
            tests={x: describe(items[k]) for x, k in aliases.items()},
            focus=focuses,
            alternative=t.s["alternative"],
            background=bg,
        ),
        validate,
    )
    return dict(
        measures={
            f"m{n}": dict(m, id=aliases[m["id"]])
            for n, m in enumerate(response["measures"])
        },
        focus={
            k: dict(r, tests=[aliases[x] for x in r["tests"]])
            for k, r in response["focus"].items()
        },
    )


def validate_levels(r, keys, facts):
    exact(r["levels"], keys)
    for v in r["levels"].values():
        words(v["why"])
        if v["scenario"] is None or v["alternative"] is None:
            require(v["scenario"] is v["alternative"] is None, "Abstain on both arms")
            continue
        require(
            isinstance(v["sources"], list)
            and v["sources"]
            and set(v["sources"]) <= facts.keys(),
            "Cite supporting fact IDs",
        )
        for arm in ["scenario", "alternative"]:
            row = v[arm]
            require(
                isinstance(row, list)
                and len(row) == 4
                and all(type(x) in (float, int) and math.isfinite(x) for x in row)
                and row[1] <= row[2] <= row[3],
                "Expected mean, p10, p50, p90 in units",
            )


def estimate(t, plan, items, bg):
    def jobs(n, chunk):
        packet = {
            k: dict(
                quantity=m["quantity"], unit=m["unit"], window=describe(items[m["id"]])
            )
            for k, m in chunk.items()
        }
        task = 'Estimate levels in the exact supplied units, population and dates for each world separately. Give [unconditional mean, p10, p50, p90] in that order. Include non-occurrence if defined. Cite evidence IDs and explain assumptions. If incomparable or unsupported, return null for both arrays and explain. Return {"levels":{"m0":{"scenario":[12,4,10,23],"alternative":[14,6,13,21],"sources":["f0"],"why":"drivers and limits"}}}.'
        return [
            (
                f"levels-{n}",
                seat,
                task,
                dict(measures=packet, alternative=t.s["alternative"], background=bg),
                lambda r: validate_levels(r, packet, bg["facts"]),
            )
            for seat in range(2)
        ]

    rows = {k: dict(**m, estimates=[]) for k, m in plan["measures"].items()}
    for r in t.wave(j for n, b in batches(plan["measures"]) for j in jobs(n, b)):
        for k, v in r["levels"].items():
            rows[k]["estimates"].append(v)
    for m in rows.values():
        for key in ["scenario", "alternative"]:
            estimates = [r[key] for r in m["estimates"]]
            m[key] = sum(v[0] / 2 for v in estimates) if all(estimates) else None
        m["change"] = (
            m["scenario"] - m["alternative"] if m["scenario"] is not None else None
        )
    return t.save("magnitudes", dict(focus=plan["focus"], measures=rows))
