"""Human-readable and reusable counterfactual tables."""

from core import read
from effects import shortlist


def exports(t, table):
    rows = read(t.root / "effects.json")
    m = read(t.root / "magnitudes.json")
    selection = t.save("highlights", shortlist(rows))
    effects = []
    timing = []
    for k, v in rows.items():
        clock = v["timing"]
        record = dict(
            id=k,
            group=v["group"],
            question=v["test"],
            kind=v["kind"],
            start=v["start"],
            end=v["end"],
            family=v["family"],
            pivotal=v["pivotal"],
            usable=v["usable"],
            comparison=v["comparison"],
            scenario_pct=100 * v["p"],
            alternative_pct=100 * v["alternative"],
            change_pp=v["change_pp"],
            multiple=v["multiple"],
            seat_a_change_pp=v["seat_pp"][0],
            seat_b_change_pp=v["seat_pp"][1],
            opposite=v["opposite"],
            shared_pp=v["shared_pp"],
            unaided_pct=100 * v["prior"],
            revision_pp=v["revision_pp"],
            revision_bits=v["revision_bits"],
            hits=v["hits"],
            either=v["either"],
            lists=v["lists"],
            discovery_bits=v["discovery_bits"],
            days=None,
            low_days=None,
            high_days=None,
            conditional_days=None,
            speed_days=None,
            incidence_days=None,
            earlier_min=None,
            earlier_max=None,
            later_min=None,
            later_max=None,
            limit=" / ".join(v["missing_timing"]),
        )
        if clock:
            record.update(
                days=clock["days"],
                low_days=clock["low"],
                high_days=clock["high"],
                conditional_days=clock["conditional_days"],
                speed_days=clock["speed_days"],
                incidence_days=clock["incidence_days"],
                earlier_min=clock["earlier"][0],
                earlier_max=clock["earlier"][1],
                later_min=clock["later"][0],
                later_max=clock["later"][1],
            )
            for day, p, b in zip(
                clock["ends"], clock["scenario"]["cdf"], clock["alternative"]["cdf"]
            ):
                timing.append(
                    dict(
                        id=k,
                        day=day,
                        scenario_pct=100 * p,
                        alternative_pct=100 * b,
                        change_pp=100 * (p - b),
                    )
                )
        effects.append(record)
    table(t, "effects.csv", effects)
    table(t, "timing.csv", timing)
    levels = []
    for k, q in m["measures"].items():
        for i, v in enumerate(q["estimates"]):
            level = dict(
                measure=k,
                id=q["id"],
                quantity=q["quantity"],
                unit=q["unit"],
                seat="AB"[i],
                panel_change=q["change"],
                reason=v["why"],
            )
            for name in ("scenario", "alternative"):
                for field, value in zip(
                    ("mean", "p10", "p50", "p90"), v[name] or [None] * 4
                ):
                    level[name + "_" + field] = value
            levels.append(level)
    if levels:
        table(t, "magnitudes.csv", levels)
    return selection


def packet(t):
    data = read(t.root / "effects.json")
    m = read(t.root / "magnitudes.json")
    short = read(t.root / "highlights.json")
    return dict(
        rankings=short,
        focus=m["focus"],
        magnitudes=m["measures"],
        effects={
            k: dict(
                change_pp=v["change_pp"],
                recall_hits=v["hits"],
                lists=v["lists"],
                revision_pp=v["revision_pp"],
                comparison=v["comparison"],
                opposite=v["opposite"],
                wait_days=[v["timing"][name] for name in ("low", "days", "high")]
                if v["timing"]
                else None,
            )
            for k, v in data.items()
            if v["group"] == "outcome"
        },
    )


def paragraphs(t):
    rows = read(t.root / "effects.json")
    data = read(t.root / "magnitudes.json")
    hot = read(t.root / "highlights.json")
    available = sum(bool(v["timing"]) for v in rows.values())
    eligible = sum(v["kind"] == "by" for v in rows.values())
    lines = [
        "## What changes between worlds?",
        "",
        "All differences run from the alternative to the opening. A positive time difference means longer waiting through the deadline. The estimate includes milestones that never occur within the window. Brackets give the range from uncertain dates inside intervals.",
        "",
        f"[Compare all {len(rows)} tests](effects.csv) · [Timing curves for {available} of {eligible} cumulative tests](timing.csv) · [Measurement definitions and uncertainty](magnitudes.json)",
        "",
        "Recall counts show how many unaided lists both reviewers matched to a lead. Revision compares researched odds with independent estimates given the same question without evidence. Highlights use one reviewed outcome per family and omit comparisons flagged by either seat. All rows remain available.",
        "",
    ]
    for section, title in [
        ("largest", "Largest probability changes"),
        (
            "overlooked",
            "Missed by both reviewers on every unaided list, with agreement on direction",
        ),
        ("revised", "Largest research revisions"),
        ("timing", "Largest shifts in waiting time"),
    ]:
        lines += ["### " + title, ""]
        if not hot[section]:
            lines += ["No qualifying outcomes.", ""]
        for k in hot[section][:3]:
            r = rows[k]
            info = f"{100 * r['alternative']:.2f}% → {100 * r['p']:.2f}% ({r['change_pp']:+.2f} pp)"
            if r["multiple"] is not None:
                info += f", {r['multiple']:.3g}×"
            if section == "timing":
                x = r["timing"]
                info += f", {x['days']:+.1f} days [{x['low']:+.1f}, {x['high']:+.1f}]"
            info += f". Unaided recall {r['hits']}/{r['lists']}. Research revision {r['revision_pp']:+.2f} pp."
            if r["opposite"]:
                info += " Forecasters disagree on the sign of the effect."
            lines += [f"- **{k}** · {r['test']} (day {r['end']}) · {info}"]
        lines += [""]
    for k, focus in data["focus"].items():
        lines += ["### " + t.s["focus"][int(k[1:])], "", focus["reason"], ""]
        for key in focus["tests"]:
            v = rows[key]
            stats = f"{100 * v['alternative']:.2f}% → {100 * v['p']:.2f}% ({v['change_pp']:+.2f} pp)"
            clock = v["timing"]
            if clock:
                stats += f". Expected wait {clock['days']:+.1f} days [{clock['low']:+.1f}, {clock['high']:+.1f}]. Missed deadline {100 * clock['alternative']['miss']:.1f}% → {100 * clock['scenario']['miss']:.1f}%."
                if clock["conditional_days"] is not None:
                    stats += f" Among successes in each world {clock['conditional_days']:+.1f} days."
            elif v["kind"] == "by":
                stats += ". Timing unavailable. " + " ".join(v["missing_timing"])
            if v["opposite"]:
                stats += " The forecasters disagree on direction."
            if v["comparison"] != "comparable":
                stats += " Check premise comparability."
            lines += [f"- **{key}** · {v['test']} (day {v['end']}) · {stats}"]
        lines += [""]
    if data["measures"]:
        lines += [
            "### Measured quantities",
            "",
            "[Individual estimates and 10th, 50th and 90th percentiles](magnitudes.csv)",
            "",
        ]
    for q in data["measures"].values():
        result = (
            "No pooled estimate"
            if q["change"] is None
            else f"{q['alternative']:.5g} → {q['scenario']:.5g} ({q['change']:+.5g})"
        )
        lines += [f"- {q['quantity']} ({q['unit']}, {q['id']}) · {result}"]
    return lines + [""]
