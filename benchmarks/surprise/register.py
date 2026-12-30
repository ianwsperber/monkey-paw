"""Build a concise view of a checked study and lock selections for later scoring."""

import argparse
import csv
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

import clocks
import evaluate as ev


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def change(a, b, unit):
    return dict(
        unit=unit,
        alternative=b,
        scenario=a,
        change=a - b if a is not None and b is not None else None,
    )


def card(row):
    """Model estimates in the same direction throughout. Do not hide warnings."""
    result = dict(probability_pct=100 * row["p"])
    warnings = []
    if not row["usable"]:
        warnings.append("review_failed")
    if row["comparison"] != "comparable":
        warnings.append(row["comparison"])
    if row["opposite"]:
        warnings.append("opposite_effects")
    eligible = row["usable"] and row["comparison"] == "comparable"
    if eligible:
        result["effect"] = change(100 * row["p"], 100 * row["alternative"], "pp")
        clock = row["timing"]
        if clock:
            # A change in attainment alone can move restricted mean waiting time.
            result["waiting"] = dict(
                days=clock["days"],
                range_days=[clock["low"], clock["high"]],
                includes_nonattainment=True,
            )
            if clock["low"] <= 0 <= clock["high"]:
                warnings.append("timing_direction_unresolved")
    if row["either"] == 0:
        result["overlooked_on_all_lists"] = row["lists"]
    result["research_revision_pp"] = row["revision_pp"]
    if warnings:
        result["warnings"] = warnings
    return result


def quantity(m, allowed):
    if not allowed:
        return dict(status="review")
    if m["change"] is None:
        return dict(status="insufficient_estimates")
    estimates = m["estimates"]
    shifts = [v["scenario"][0] - v["alternative"][0] for v in estimates]
    return dict(
        status="opposite_effects" if min(shifts) < 0 < max(shifts) else "estimated",
        **change(m["scenario"], m["alternative"], m["unit"]),
    )


def overview(s, rows, measures):
    cards = {k: card(r) for k, r in rows.items()}
    focus = {
        k: dict(question=s["focus"][int(k[1:])], **v)
        for k, v in measures["focus"].items()
    }
    amounts = {
        k: dict(
            id=v["id"],
            quantity=v["quantity"],
            **quantity(v, "effect" in cards[v["id"]]),
        )
        for k, v in measures["measures"].items()
    }
    return dict(
        study=s["id"],
        scenario=s["event"],
        alternative=s["alternative"],
        focus=focus,
        tests=cards,
        quantities=amounts,
    )


def cohorts(rows):
    """No labels or dates of resolution used. Retain complete ranked sets."""
    eligible = {
        k: r
        for k, r in rows.items()
        if r["group"] == "outcome" and r["usable"] and r["comparison"] == "comparable"
    }

    def rank(key):
        by_family = {}
        for k, v in sorted(
            eligible.items(), key=lambda pair: (-round(key(pair[1]), 12), pair[0])
        ):
            if key(v) > 0:
                by_family.setdefault(v["family"], k)
        return list(by_family.values())

    return dict(
        revision=rank(lambda v: abs(v["revision_pp"])),
        divergence=rank(lambda v: v["revision_bits"]),
        overlooked_effect=rank(lambda v: 0 if v["either"] else abs(v["shared_pp"])),
        effect=rank(lambda v: abs(v["change_pp"])),
        upward=rank(lambda v: v["revision_pp"]),
        downward=rank(lambda v: -v["revision_pp"]),
    )


def blind_rows(s, rows):
    def when(day):
        return str(date.fromisoformat(s["start"]) + timedelta(days=day - 1))

    return [
        dict(
            key=k,
            test=r["test"],
            kind=r["kind"],
            start=when(r["start"]),
            through=when(r["end"]),
            outcome="",
            source="",
            reason="",
        )
        for k, r in sorted(rows.items())
        if r["group"] == "outcome"
    ]


def freeze(root, dest):
    manifest = ev.read(root / "complete.json")
    files = ["study.json", "effects.json", "magnitudes.json"]
    for name in files:
        if digest(root / name) != manifest["files"][name]:
            raise ValueError("Input changed " + name)
    s, rows, m = [ev.read(root / f) for f in files]
    if s["id"] != manifest["study"] or s["protocol"] != "full-0.4":
        raise ValueError("Wrong study or protocol")
    dest.mkdir(exist_ok=True, parents=True)
    targets = [dest / name for name in ["summary.json", "blind.csv", "lock.json"]]
    if any(p.exists() for p in targets):
        raise ValueError("Choose an empty destination")
    summary = overview(s, rows, m)
    check = clocks.audit(
        dict(
            id=k,
            question=r["test"],
            kind=r["kind"],
            start=r["start"],
            end=r["end"],
            scenario_pct=r["p"] * 100,
            comparison_pct=r["alternative"] * 100,
        )
        for k, r in rows.items()
        if r["group"] == "outcome"
    )
    for k in check["flagged"]:
        summary["tests"][k].setdefault("warnings", []).append("cumulative_conflict")
    ev.write(targets[0], summary)
    ev.table(targets[1], blind_rows(s, rows))
    ev.write(
        targets[2],
        dict(
            study=s["id"],
            effects_sha256=digest(root / "effects.json"),
            blind_sha256=digest(targets[1]),
            rankings=cohorts(rows),
        ),
    )


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def score(root, dest, rulings, through):
    lock = ev.read(dest / "lock.json")
    if (
        digest(root / "effects.json") != lock["effects_sha256"]
        or digest(dest / "blind.csv") != lock["blind_sha256"]
    ):
        raise ValueError("Forecast or resolution template changed")
    rows = ev.read(root / "effects.json")
    if cohorts(rows) != lock["rankings"]:
        raise ValueError("Changed selections")
    data = read_csv(rulings)
    fixed = read_csv(dest / "blind.csv")
    if len(data) != len(fixed):
        raise ValueError("Return every test, including unresolved ones")
    labels = {}
    for orig, r in zip(fixed, sorted(data, key=lambda v: v["key"])):
        if set(r) != set(orig) or any(
            r[k] != orig[k] for k in ("key", "test", "kind", "start", "through")
        ):
            raise ValueError("Question changed")
        if r["outcome"] not in ("", "0", "1"):
            raise ValueError("Invalid outcome")
        if r["outcome"]:
            if (
                not r["source"].strip()
                or not r["reason"].strip()
                or date.fromisoformat(orig["through"]) > through
            ):
                raise ValueError("Need evidence and elapsed deadline")
            labels[r["key"]] = int(r["outcome"])

    def report(keys):
        result = []
        for k in keys:
            v = rows[k]
            result.append(
                dict(
                    y=labels.get(k),
                    direct=v["prior"],
                    informed=v["p"],
                    revision=v["p"] - v["prior"],
                )
            )
        stats = ev.outcomes(result)
        # Selecting by counterfactual effect says nothing about which answer is predicted.
        return dict(
            stats,
            yes=sum(r["y"] == 1 for r in result),
            unchanged=sum(r["revision"] == 0 and r["y"] is not None for r in result),
        )

    out = dict(
        study=lock["study"],
        through=str(through),
        all=report([r["key"] for r in fixed]),
        cohorts={},
    )
    for name, keys in lock["rankings"].items():
        out["cohorts"][name] = dict(
            top3=report(keys[:3]), top10=report(keys[:10]), all=report(keys)
        )
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", type=Path)
    p.add_argument("register", type=Path)
    p.add_argument("--rulings", type=Path)
    p.add_argument("--through", type=date.fromisoformat)
    args = p.parse_args()
    if args.rulings and args.through:
        print(
            json.dumps(
                score(args.study, args.register, args.rulings, args.through),
                indent=2,
                allow_nan=False,
            )
        )
    elif args.rulings or args.through:
        p.error("Use --rulings and --through together")
    else:
        freeze(args.study, args.register)


if __name__ == "__main__":
    main()
