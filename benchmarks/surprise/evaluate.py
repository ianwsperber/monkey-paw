"""Predefined retrospective audit. Forecasts were frozen before this reanalysis."""

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "plugins/monkey-paw/skills/monkey-paw/engine"))
from effects import divergence, shared


def read(p):
    return json.loads(p.read_text())


def write(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def table(p, records):
    with p.open("w", encoding="utf-8", newline="") as f:
        dest = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        dest.writeheader()
        for row in records:
            dest.writerow(
                {
                    k: "'" + v
                    if isinstance(v, str)
                    and v.lstrip().startswith(("=", "@", "+", "-"))
                    else v
                    for k, v in row.items()
                }
            )


def flag(v, p, q, r):
    require = lambda a: type(a) in (int, float) and 0 <= a <= 1
    if not all(map(require, [p, q, r])):
        raise ValueError("Invalid probability")
    return dict(
        revision=q - p,
        bits=divergence(q, p),
        common=shared([q - p, r - p]),
        strict_miss=None if v is None else not any(v),
        loose_miss=None if v is None else not (v[0].keys() & v[1].keys()),
    )


def assemble(data, recall=None):
    if recall is not None and data.keys() != recall.keys():
        raise ValueError("Mismatched cases")
    result = {}
    for c, bank in data.items():
        if recall is not None and not (
            bank.keys() == recall[c]["votes"].keys() == recall[c]["questions"].keys()
        ):
            raise ValueError("Mismatched bank")
        out = []
        for k, r in bank.items():
            a = r["direct"]
            b = r.get("archive", r.get("two_pivots"))
            d = r.get("closed", r.get("single_pivot"))
            votes = recall[c]["votes"][k] if recall is not None else None
            if votes is not None:
                if len(votes) != 2 or any(
                    i not in ("l0", "l1") or type(j) != int or not 1 <= j <= 12
                    for seat in votes
                    for i, j in seat.items()
                ):
                    raise ValueError("Bad list citation")
            y = r["outcome"]
            if y is not None and (type(y) != int or y not in [0, 1]):
                raise ValueError("Invalid ruling")
            out.append(
                dict(
                    case=c,
                    id=k,
                    family=r.get("family", k),
                    direct=a,
                    informed=b,
                    control=d,
                    y=y,
                    **flag(votes, a, b, d),
                )
            )
        if not any(r["y"] is not None for r in out):
            raise ValueError("Entirely unresolved bank")
        result[c] = out
    return result


def orient(x, d):
    return x if d > 0 else 1 - x


def score(p, y):
    return (p - y) ** 2, -math.log(min(0.999, max(0.001, orient(p, 1 if y else -1))))


def select(rows, order, *, subset=None, count=3):
    """No label inspection here. Omit literal ties since they lack a direction."""

    def key(r):
        if order == "js":
            return r["bits"]
        if order == "points":
            return abs(r["revision"])
        if order == "agreement":
            return abs(r["common"])
        if order == "confidence":
            return orient(r["informed"], r["revision"])
        if order == "all":
            return 1
        raise ValueError(order)

    ranked = [
        (key(r), r)
        for r in rows
        if r["revision"]
        and (not subset or r[subset])
        and (order != "agreement" or r["common"])
    ]
    selected = []
    seen = set()
    for _, r in sorted(ranked, key=lambda pair: (-round(pair[0], 12), pair[1]["id"])):
        if count is not None and r["family"] in seen:
            continue
        selected.append(r)
        seen.add(r["family"])
        if len(selected) == count:
            break
    return selected


def avg(items):
    items = list(items)
    return mean(items) if items else None


def outcomes(rows):
    known = [v for v in rows if v["y"] is not None]
    positive = [v for v in known if v["revision"] > 0]
    negative = [v for v in known if v["revision"] < 0]
    yes = sum(r["y"] for r in positive)
    no = sum(1 - r["y"] for r in negative)
    res = dict(
        selected=len(rows),
        resolved=len(known),
        direction_hits=yes + no,
        upward=len(positive),
        upward_yes=yes,
        downward=len(negative),
        downward_no=no,
        low_prior_up=sum(r["direct"] < 0.5 for r in positive),
        low_prior_yes=sum(r["y"] for r in positive if r["direct"] < 0.5),
        up_prior=avg(r["direct"] for r in positive),
        up_informed=avg(r["informed"] for r in positive),
        hit_rate=(yes + no) / (len(positive) + len(negative))
        if positive or negative
        else None,
    )
    for arm in ["direct", "informed"]:
        res[arm + "_direction"] = avg(
            orient(r[arm], r["revision"]) for r in known if r["revision"]
        )
        for i, loss in enumerate(["brier", "log"]):
            res[arm + "_" + loss] = avg(score(r[arm], r["y"])[i] for r in known)
    return res


def rankings(cases, primary=True):
    selections = []
    result = {}
    opts = [(a, None, 3) for a in ["js", "points", "agreement", "confidence"]] + [
        ("all", None, None)
    ]
    if primary:
        opts += [
            ("all", k, None) for k in ["strict_miss", "loose_miss", "recalled"]
        ] + [("points", "strict_miss", 3)]
    for method, subset, n in opts:
        name = "_".join(x for x in [method, subset] if x)
        chosen = []
        for c, rows in cases.items():
            rs = [
                dict(
                    r,
                    recalled=None if r["strict_miss"] is None else not r["strict_miss"],
                )
                for r in rows
            ]
            for rank, r in enumerate(select(rs, method, subset=subset, count=n), 1):
                chosen.append(r)
                selections.append(dict(series=name, rank=rank, **r))
        by_case = {c: outcomes([r for r in chosen if r["case"] == c]) for c in cases}
        macro = {
            k: avg(v[k] for v in by_case.values() if v[k] is not None)
            for k in [
                "hit_rate",
                "direct_direction",
                "informed_direction",
                "direct_brier",
                "informed_brier",
                "direct_log",
                "informed_log",
            ]
        }
        result[name] = dict(total=outcomes(chosen), macro=macro, cases=by_case)
    return result, selections


def weighted(rows, family=False):
    groups = defaultdict(list)
    for r in rows:
        if r["y"] is not None:
            groups[r["family"] if family else r["id"]].append(r)
    for group in groups.values():
        for r in group:
            yield r, 1 / len(groups) / len(group)


def training_weight(cases, heldout, family=False):
    """Least squares along the prior-to-informed segment, holding out the entire event."""
    num = den = 0.0
    for c, rows in cases.items():
        if c == heldout:
            continue
        for r, w in weighted(rows, family):
            num += w * r["revision"] * (r["y"] - r["direct"])
            den += w * r["revision"] ** 2
    return min(1, max(0, num / den)) if den else 0


def candidates(r, w):
    a, b = r["direct"], r["informed"]
    return dict(
        direct=a,
        control=r["control"],
        informed=b,
        halfway=(a + b) / 2,
        agree_only=b if r["common"] else a,
        held_out=a + w * (b - a),
    )


def calibration(cases, family=False):
    by_case = {}
    weight = {}
    for c, rows in cases.items():
        w = weight[c] = training_weight(cases, c, family)
        report = {}
        for r, u in weighted(rows, family):
            for m, p in candidates(r, w).items():
                stats = report.setdefault(m, [0, 0])
                for j, x in enumerate(score(p, r["y"])):
                    stats[j] += u * x
        by_case[c] = report
    macro = {
        m: [mean(v[m][i] for v in by_case.values()) for i in (0, 1)] for m in report
    }
    both = {
        m: sum(
            all(v[m][i] < v["informed"][i] for i in (0, 1)) for v in by_case.values()
        )
        for m in report
    }
    # Missing labels get both possible rulings. Keep fitted weights frozen.
    bounds = {}
    if not family:
        for m in report:
            bounds[m] = []
            for idx in (0, 1):
                endpoints = []
                for fn in (min, max):

                    def gain(c, r):
                        labels = [0, 1] if r["y"] is None else [r["y"]]
                        return fn(
                            score(candidates(r, weight[c])[m], y)[idx]
                            - score(r["informed"], y)[idx]
                            for y in labels
                        )

                    endpoints.append(
                        mean(
                            mean(gain(c, r) for r in rows) for c, rows in cases.items()
                        )
                    )
                bounds[m].append(endpoints)
    return dict(
        macro=macro,
        events=by_case,
        better_both=both,
        weights=weight,
        missing_delta_vs_informed=bounds,
    )


def audit(cases, primary):
    scores, chosen = rankings(cases, primary)
    largest = max(cases, key=lambda c: len(cases[c]))
    out = dict(
        count=sum(map(len, cases.values())),
        resolved=sum(r["y"] is not None for rows in cases.values() for r in rows),
        rankings=scores,
        calibration=calibration(cases),
        grouped=calibration(cases, True),
        excluded=largest,
        without_largest=calibration({c: v for c, v in cases.items() if c != largest}),
    )
    return out, chosen


def same_information(data, controls):
    """Exploratory follow-up. Use fixed scores with no model fitting."""
    contrasts = {}
    for name, prior, after in [
        ("structure_only", "direct", "closed"),
        ("notes_after_structure", "closed", "archive"),
        ("structure_after_notes", "single_notes", "archive"),
        ("notes_only", "direct", "single_notes"),
    ]:
        banks = {}
        for c, rows in data.items():
            single = controls[c]["single_notes"]
            if "single_notes" in (prior, after) and single is None:
                continue
            if single is not None and single.keys() != rows.keys():
                raise ValueError("Mismatched control")
            banks[c] = {}
            for k, r in rows.items():
                arms = dict(r, single_notes=single[k] if single else None)
                banks[c][k] = dict(r, direct=arms[prior], archive=arms[after])
        trials = assemble(banks)
        scores, _ = rankings(trials, False)
        stats = calibration(trials)
        contrasts[name] = dict(
            events=list(trials),
            metrics={k: stats["macro"][k] for k in ("direct", "informed")},
            cases={
                k: {m: v[m] for m in ("direct", "informed")}
                for k, v in stats["events"].items()
            },
            top_three=scores["js"],
        )
    return contrasts


def run(dest):
    dest.mkdir(parents=True, exist_ok=True)
    write(
        dest / "controls.json",
        same_information(read(HERE / "rulings.json"), read(HERE / "controls.json")),
    )
    for tag, cases in [
        (
            "historical",
            assemble(read(HERE / "rulings.json"), read(HERE / "recall.json")),
        ),
        ("pivot", assemble(read(HERE.parent / "answers.json"))),
    ]:
        report, chosen = audit(cases, tag == "historical")
        write(dest / (tag + ".json"), report)
        table(dest / (tag + ".csv"), chosen)
        print(tag, report["count"], report["resolved"])
        for k, v in report["rankings"].items():
            t = v["total"]
            print(
                k,
                *(
                    t[x]
                    for x in [
                        "resolved",
                        "direction_hits",
                        "upward",
                        "upward_yes",
                        "low_prior_up",
                        "low_prior_yes",
                    ]
                ),
                *(
                    round(v["macro"][x] or 0, 4)
                    for x in [
                        "direct_direction",
                        "informed_direction",
                        "direct_brier",
                        "informed_brier",
                    ]
                ),
            )
        for name in ["calibration", "grouped", "without_largest"]:
            v = report[name]
            print(
                name,
                {
                    k: [round(y, 4) for y in arr] + [v["better_both"][k]]
                    for k, arr in v["macro"].items()
                },
            )


if __name__ == "__main__":
    run(HERE / "results")
