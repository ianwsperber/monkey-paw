"""Regenerate the forecast register, synthesis, decision panel and local explorer."""

import base64
import csv
import io
import json
import zlib
from datetime import timedelta
from hashlib import sha256
from pathlib import Path

import comparisons
import numpy as np
from core import dump, exact, output, read, require, words

VIEW = Path(__file__).with_name("view")


def artifact(t, name, value):
    p = t.root / name
    t.files.add(name)
    if p.exists():
        require(p.read_text() == value, "Changed output " + name)
    else:
        require(t.live, "Missing output " + name)
        with output(p) as f:
            f.write(value.encode())


def table(t, name, rows):
    data = io.StringIO()
    writer = csv.DictWriter(data, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                k: (
                    "'" + v
                    if isinstance(v, str)
                    and v.lstrip().startswith(("=", "+", "-", "@"))
                    else v
                )
                for k, v in row.items()
            }
        )
    artifact(t, name, data.getvalue())


def pct(p):
    return "unavailable" if p is None else f"{p * 100:.2f}%"


def registry(t, p, paths, prices, ratings):
    register = []
    forecasts = []

    def day(i):
        return str(t.start + timedelta(days=i - 1))

    def add(i, q, v):
        register.append(
            {
                "key": i,
                "from": day(q["start"]),
                "through": day(q["end"]),
                "kind": q["kind"],
                "test": q["test"],
                "forecast_pct": round(v * 100, 8),
                "outcome_0_or_1": "",
                "source": "",
                "notes": "",
            }
        )

    for k, v in prices.items():
        add(k, v, v["p"])
        forecasts.append(
            dict(
                id=k,
                kind=v["kind"],
                start=v["start"],
                end=v["end"],
                question=v["test"],
                pivotal=ratings[k]["pivotal"],
                usable=ratings[k]["usable"],
                bad_timing=ratings[k]["badTime"],
                apt_timing=ratings[k]["apt"],
                defining=ratings[k]["defining"],
                decision=ratings[k]["decision"],
                family=ratings[k]["family"],
                scenario_pct=v["p"] * 100,
                comparison_pct=v["alternative"] * 100,
                change_pp=(v["p"] - v["alternative"]) * 100,
                seat_a_pct=v["providers"][0]["yes"] * 100,
                seat_b_pct=v["providers"][1]["yes"] * 100,
                spread_pp=100 * v["spread"],
                implied_pct=100 * v["implied"] if "implied" in v else "",
                gap_pp=v.get("gap_pp", ""),
            )
        )
    timeline = []
    for d in t.days:
        rows = [m["days"][str(d)] for m in paths["models"]]
        weights = [sum(c) / 2 for c in zip(*rows)]
        for count, label, test in (
            (1, "narrow", p["states"][0]),
            (2, "broad", p["broad"]),
        ):
            add(
                f"{label}-{d}",
                dict(start=1, end=d, kind="by", test=test + " " + p["resolution"]),
                sum(weights[:count]),
            )
        timeline.append(
            dict(
                day=d,
                through=day(d),
                narrow=weights[0],
                broad=sum(weights[:2]),
                alternative_state=weights[2],
                residual=weights[3],
            )
        )
    for i, q in enumerate(p["targets"]):
        add(f"t{i}", q, paths["comparisons"][f"t{i}"]["implied"])
    for row in timeline:
        for k in ("narrow", "broad"):
            p_now = row[k]
            row[k + "_later_if_absent"] = (
                max(0, timeline[-1][k] - p_now) / (1 - p_now) if p_now < 1 else None
            )
    table(t, "benchmark.csv", sorted(register, key=lambda r: r["through"]))
    table(t, "forecasts.csv", forecasts)
    table(t, "checkpoints.csv", timeline)
    signals = read(t.root / "signals.json")
    table(
        t,
        "signals.csv",
        [
            dict(
                signal=p["signals"][int(k[1:])]["test"],
                day=p["signals"][int(k[1:])]["end"],
                endpoint=j,
                signal_p=v["chance"],
                prior=v["prior"],
                yes=v["yes"],
                no=v["no"],
                ratio_a=v["ratios"][0],
                ratio_b=v["ratios"][1],
            )
            for k, row in signals.items()
            for j, v in row.items()
        ],
    )
    if "matched" in t.s:
        prior = read(t.root / "reference.json")
        exact(prior, prices)
        table(
            t,
            "changes.csv",
            [
                dict(
                    id=k,
                    test=v["test"],
                    previous_pct=100 * prior[k]["p"],
                    current_pct=100 * v["p"],
                    difference_pp=100 * (v["p"] - prior[k]["p"]),
                )
                for k, v in prices.items()
            ],
        )
    return timeline


# Leave space below the CLI's 1,048,576-character ceiling for the study,
# instructions, validation feedback and framing. Never truncate a measurement.
REPORT_LIMIT = 1_000_000


def partitions(findings, limit):
    tests = findings["tests"]
    cf = findings["counterfactual"]
    levels = cf["magnitudes"]
    require(
        set(cf["effects"]) == set(tests)
        and all(m["id"] in tests for m in levels.values()),
        "Unlinked synthesis inputs",
    )

    def subset(ids):
        return dict(
            findings,
            tests={k: tests[k] for k in ids},
            counterfactual=dict(
                cf,
                effects={k: cf["effects"][k] for k in ids},
                magnitudes={k: v for k, v in levels.items() if v["id"] in ids},
            ),
        )

    def split(keys):
        packet = subset(set(keys))
        if len(dump(packet)) <= limit:
            yield packet
            return
        require(len(keys) > 1, "A single outcome exceeds report capacity")
        middle = len(keys) // 2
        yield from split(keys[:middle])
        yield from split(keys[middle:])

    return list(split(sorted(tests)))


def staged_report(t, findings, limit=REPORT_LIMIT):
    if len(dump(findings)) <= limit:
        return findings
    # Preserve the exact replay of a previously completed single-pass report.
    if (t.root / "calls/synthesis-a.json").exists() and not (
        t.root / "calls/brief-0-a.json"
    ).exists():
        return findings
    chunks = partitions(findings, limit)

    def job(i, packet):
        def validate(r):
            words(r["brief"])
            for key, available in [
                ("tests", packet["tests"]),
                ("sources", packet["background"]["facts"]),
            ]:
                require(
                    isinstance(r[key], list)
                    and r[key]
                    and set(r[key]) <= available.keys(),
                    "Invalid briefing citations for " + key,
                )

        return (
            f"brief-{i}",
            i % 2,
            'Review all exploratory tests, effects and quantities in this part of the study. Other parts share the same panel, focus and rankings. Test tuple is wording, end day, direct, alternative, panel spread, pivotal, implied minus direct in percentage points. Summarize material and contrary findings for synthesis, including the focus questions, uncertainty, tails and less obvious consequences. Distinguish alternative effects, waiting through deadline including misses, and changes from unaided estimates. State limitations, abstentions, comparisons flagged for review and contrary signs. Cite supplied IDs inline and in the arrays. Include only test IDs present under tests here. Return {"brief":"evidence and findings","tests":["ID"],"sources":["f0"]}.',
            packet,
            validate,
        )

    briefs = t.wave(job(i, packet) for i, packet in enumerate(chunks))
    t.save(
        "briefs",
        [
            dict(
                included=sorted(p["tests"]),
                **{k: b[k] for k in ("brief", "tests", "sources")},
            )
            for p, b in zip(chunks, briefs)
        ],
    )
    cited = {k for b in briefs for k in b["tests"]}
    cf = findings["counterfactual"]
    result = dict(
        findings,
        briefs=briefs,
        tests={k: v for k, v in findings["tests"].items() if k in cited},
        counterfactual=dict(
            cf,
            effects={k: v for k, v in cf["effects"].items() if k in cited},
            magnitudes={k: v for k, v in cf["magnitudes"].items() if v["id"] in cited},
        ),
    )
    if len(dump(result)) > limit:
        # Citing every test is legitimate. Keep all the prose briefs, the
        # numerical panel and every quantity mean, with one shared field key.
        def display(n):
            return round(n, 6) if isinstance(n, float) else n

        result["index_guide"] = (
            "Full wording and measurement contracts were reviewed in the briefs. The first test field now points to that brief by zero-based position. "
            "Use only claims supported in brief text. Effect tuples are [change_pp, recall_hits, lists, revision_pp, comparison, opposite, wait_days(low,mid,high) or null]. "
            "Magnitude tuples are [test ID, unit, scenario mean, alternative mean, change]. Null is unavailable. Numeric index rounds to six decimals."
        )
        parts = {k: i for i, b in enumerate(briefs) for k in b["tests"]}
        result["tests"] = {
            k: [parts[k], *map(display, row[1:])] for k, row in result["tests"].items()
        }
        c = result["counterfactual"]
        fields = [
            "change_pp",
            "recall_hits",
            "lists",
            "revision_pp",
            "comparison",
            "opposite",
        ]
        c["effects"] = {
            k: [
                *(display(v[x]) for x in fields),
                list(map(display, v["wait_days"])) if v["wait_days"] else None,
            ]
            for k, v in c["effects"].items()
        }
        c["magnitudes"] = {
            k: [
                v["id"],
                v["unit"],
                *(display(v[x]) for x in ("scenario", "alternative", "change")),
            ]
            for k, v in c["magnitudes"].items()
        }
    require(len(dump(result)) <= limit, "Cited findings exceed report capacity")
    return result


def synthesis(t, d, p, paths, prices, ratings, timeline):
    facts = d["background"]["facts"]
    topics = [
        "opening",
        "decisions",
        "consequences",
        "surprises",
        "disagreement",
        "limitations",
        "watch",
    ] + [f"focus{i}" for i in range(len(t.s["focus"]))]

    def validate(r):
        exact(r["sections"], topics)
        for k, x in r["sections"].items():
            words(x["text"])
            require(
                len(x["text"].split()) >= 15
                and x["sources"]
                and set(x["sources"]) <= facts.keys(),
                "Write a supported paragraph with valid source IDs for " + k,
            )
            require(
                x["tests"] and set(x["tests"]) <= findings["tests"].keys(),
                "Cite actual forecast IDs",
            )
        require(
            len(set(v["text"] for v in r["sections"].values())) == len(topics),
            "Repeated summary",
        )

    findings = dict(
        focus=t.s["focus"],
        focus_analysis=d["focus"],
        background=d["background"],
        alternative=t.s["alternative"],
        timeline=timeline,
        partition=p,
        branches=paths["comparisons"],
        signals=read(t.root / "signals.json"),
        tests={
            k: [
                x["test"],
                x["end"],
                x["p"],
                x["alternative"],
                x["spread"],
                ratings[k]["pivotal"],
                x.get("gap_pp"),
            ]
            for k, x in prices.items()
        },
        counterfactual=comparisons.packet(t),
        sections=topics,
    )
    if "matched" not in t.s:
        findings["critique"] = read(t.root / "challenge.json")["reviews"]
    findings = staged_report(t, findings)
    result = t.call(
        "synthesis",
        0,
        'Write a substantive, distinct paragraph for each supplied section. Cite matching fact and exploratory test IDs for each. Test tuple is wording, end day, direct, alternative, panel spread, pivotal, implied minus direct in percentage points. Separate facts, scenarios and model judgments. Address contrary evidence, both paths, timing, feedback, important tails, falsifiers and unaddressed gaps. Give each focus a matched effect in its natural units, uncertainty and non-attainment. Explain any unavailable comparison. Use supplied measured quantities and waiting time estimates. Positive wait_days means later under the opening, including non-attainment capped at the horizon. The range reflects date intervals only. Separate uplift versus the alternative, revision from an unaided prompted probability and recall on independent idea lists. Do not infer causal effects from selection. Flag opposite signs and comparisons settled by definition. Do not claim causal identification or saturation. Return {"sections":{"opening":{"text":"at least 15 words","sources":["f0"],"tests":["ID"]}}}.',
        findings,
        validate,
    )
    t.save("synthesis", result)
    lines = [
        "# " + t.s["event"],
        "",
        f"Forecast from {t.start} through {t.s['end']}. Evidence cutoff {t.s['as_of']}. Estimates are model judgments.",
        "",
        f"Comparison world — {t.s['alternative']}",
        "",
        f"Panel of {t.s['team'][0][1]} and {t.s['team'][1][1]} at {t.s['effort']} effort. Isolated sessions can share blind spots.",
        "",
        "[Explore worlds](index.html) · [Forecasts](forecasts.csv) · [Resolution register](benchmark.csv) · [Early signals](signals.csv)",
        "",
    ]
    for i, k in enumerate(topics):
        r = result["sections"][k]
        lines += [
            "## " + (k.capitalize() if i < 7 else t.s["focus"][i - 7]),
            "",
            r["text"],
            "",
            " · ".join(f"[{j}]({facts[j]['url']})" for j in r["sources"])
            + " · "
            + ", ".join(r["tests"]),
            "",
        ]
        if k == "decisions":
            lines += (
                [
                    "| Through | Narrow | Broad including narrow | Broad later if absent through this date |",
                    "| --- | ---: | ---: | ---: |",
                ]
                + [
                    f"| {v['through']} | {pct(v['narrow'])} | {pct(v['broad'])} | {pct(v['broad_later_if_absent'])} |"
                    for v in timeline
                ]
                + ["", p["resolution"], "", p["broad"], ""]
            )
            lines += [
                f"- {pct(w)} at day {t.day} — {state}"
                for w, state in zip(paths["shares"], p["states"])
            ] + [""]
            lines += [
                "| Endpoint | Direct | Branch weighted | State 1 | State 2 | State 3 | State 4 |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
            for i, q in enumerate(p["targets"]):
                x = paths["comparisons"][f"t{i}"]
                lines += [
                    "| "
                    + " | ".join(
                        [
                            q["test"].replace("|", "/"),
                            *[
                                pct(v)
                                for v in [x["direct"], x["implied"], *x["conditional"]]
                            ],
                        ]
                    )
                    + " |"
                ]
            lines += [""]
    lines += comparisons.paragraphs(t)
    audit = read(t.root / "audit.json")
    lines += [
        "## Simulation assumptions",
        "",
        "The checkpoint forecasts are a separate panel. Filtering the exploratory simulations shows associations. It does not impose an intervention.",
        "",
        f"The reviewed model made {len(audit['edits'])} cumulative probability adjustments. See [the timing and logic audit](audit.json).",
        "",
    ]
    for total, parts in audit["rules"]["totals"].items():
        for part in parts:
            lines += [
                f"- Terminal assumption. If “{prices[part]['test']}” resolves yes, “{prices[total]['test']}” must also resolve yes by its deadline."
            ]
    lines += ["", "## Evidence", ""] + [
        f"- [{k} · {v['date']}]({v['url']}) {v['fact']} {v['caveat']}"
        for k, v in facts.items()
    ]
    artifact(t, "report.md", "\n".join(lines) + "\n")


def explorer(t, p, paths, prices, ratings, arrays, timeline, links):
    def encode(hits):
        columns = [
            np.searchsorted(v["ends"], hits[k]).astype("uint8")
            for k, v in prices.items()
        ]
        return base64.b64encode(zlib.compress(np.stack(columns).tobytes(), 4)).decode()

    data = dict(
        event=t.s["event"],
        alternative=t.s["alternative"],
        timeline=timeline,
        panel=p,
        paths=paths,
        signals=read(t.root / "signals.json"),
        prices=prices,
        ratings=ratings,
        links=links,
        effects=read(t.root / "effects.json"),
        quantities=read(t.root / "magnitudes.json"),
        highlights=read(t.root / "highlights.json"),
        focus=t.s["focus"],
        simulations=[encode(hits) for hits in arrays],
        count=len(next(iter(arrays[0].values()))),
    )
    style = "\n".join(
        (VIEW / name).read_text() for name in ["tokens.css", "components.css"]
    )
    markup = (
        (VIEW / "index.html")
        .read_text()
        .replace("/*STYLE*/", style)
        .replace("/*CODE*/", (VIEW / "view.js").read_text())
    )
    artifact(
        t,
        "index.html",
        markup.replace(
            "/*DATA*/", json.dumps(data, allow_nan=False).replace("<", "\\u003c")
        ),
    )


def build(t, d, p, paths, prices, ratings, links, arrays, audit):
    require(
        len(set(map(lambda v: v["test"].casefold().strip(), prices.values())))
        >= len(p["targets"]),
        "Degenerate catalogue",
    )
    timeline = registry(t, p, paths, prices, ratings)
    comparisons.exports(t, table)
    synthesis(t, d, p, paths, prices, ratings, timeline)
    explorer(t, p, paths, prices, ratings, arrays, timeline, links)
    table(t, "calls.csv", [t.log[k] for k in sorted(t.log)])
    checks = {
        k: len({ratings[i]["family"] for i in prices if tag in i})
        for k, tag in [
            ("open", "-open-"),
            ("systematic", "-audit-"),
            ("focused", "-focus-"),
            ("followup", "-free-"),
            ("milestone", "-soft-"),
            ("added", "added-"),
            ("challenge", "gap-"),
        ]
    }
    t.save(
        "coverage",
        dict(
            families_by_stream=checks,
            usable=sum(q["usable"] for q in ratings.values()),
            pivotal=sum(q["pivotal"] for q in ratings.values()),
            disconnected=[
                k
                for k in prices
                if not any(
                    k in (e["source"], e["target"]) and e["uses"]
                    for e in audit["edges"]
                )
            ],
        ),
    )
    files = {
        name: sha256((t.root / name).read_bytes()).hexdigest()
        for name in sorted(t.files)
    }
    t.save(
        "complete",
        dict(files=files, study=t.s["id"], workers=len(t.log), tests=len(prices)),
    )
