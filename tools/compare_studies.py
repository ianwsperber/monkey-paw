"""Compare two independently checked full study outputs, without matching on prices."""

import argparse
import csv
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/monkey-paw/skills/monkey-paw/engine"))
from core import exact, normalized, read, require, write
from team import Team


def checked(root, name):
    manifest = read(root / "complete.json")
    p = root / name
    require(
        hashlib.sha256(p.read_bytes()).hexdigest() == manifest["files"][name],
        "File changed " + name,
    )
    return p


def catalog(root):
    with checked(root, "forecasts.csv").open(newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def spec(a, b):
    p, q = [read(checked(root, "study.json")) for root in (a, b)]
    require(
        p["protocol"] == "full-0.3" and q["protocol"] == "full-0.4",
        "Expected 0.3 and 0.4",
    )
    ignore = {"id", "protocol"}
    require(
        {k: v for k, v in p.items() if k not in ignore}
        == {k: v for k, v in q.items() if k not in ignore},
        "Study definitions differ",
    )
    return dict(q, id="alignment")


def window(r):
    return (r["kind"], int(r["start"]), int(r["end"]))


def packets(t, a, b):
    # First handle unambiguous exact matches. Compare all other same-window
    # candidates, including any ambiguous literal duplicates. Never use a score cutoff.
    def group(rows):
        result = defaultdict(list)
        for k, r in rows.items():
            result[window(r), normalized(r["question"])].append(k)
        return result

    ga, gb = group(a), group(b)
    literal = {
        i[0]: gb[k][0] for k, i in ga.items() if len(i) == 1 and len(gb.get(k, [])) == 1
    }

    def aliases(rows, matched, salt):
        return {x: k for x, k in t.blind(rows, salt).items() if k not in matched}

    left = aliases(a, literal, "left")
    right = aliases(b, set(literal.values()), "right")
    lookup = defaultdict(dict)
    for x, k in right.items():
        lookup[window(b[k])]["y" + x[1:]] = k
    groups = defaultdict(dict)
    for x, k in left.items():
        w = window(a[k])
        if lookup.get(w):
            groups[w][x] = k
    blocks = []
    for w, queries in sorted(groups.items()):
        for start in range(0, len(queries), 24):
            block = dict(list(queries.items())[start : start + 24])
            blocks.append((w, block, lookup[w]))
    return literal, blocks


def match(t, a, b):
    literal, blocks = packets(t, a, b)

    def job(n, seat, w, xs, ys):
        def check(v):
            exact(v["pairs"], xs)
            for found in v["pairs"].values():
                require(
                    isinstance(found, list)
                    and len(found) == len(set(found))
                    and set(found) <= ys.keys(),
                    "Unknown or duplicate candidate",
                )

        def text(rows, keys):
            return {
                k: rows[keys[k]]["question"] for k in sorted(keys, reverse=bool(seat))
            }

        return (
            f"match-{n}",
            seat,
            'Independently align these two catalogs. Each test has the same measurement window [kind,start day,end day] in this packet. For each x return ALL y IDs that would resolve identically. Require the same actor, scope, observable action, threshold, comparison, direction and timing. When wording differs, both must imply each other in every plausible world. Reject related subjects, weaker or stronger claims, or unclear cases. [] is expected for unmatched rows. Return {"pairs":{"x0":["y5"],"x1":[]}} with all x IDs and no other fields.',
            dict(window=w, queries=text(a, xs), candidates=text(b, ys)),
            check,
        )

    replies = t.wave(
        job(n, seat, *item) for n, item in enumerate(blocks) for seat in range(2)
    )
    votes = {}
    for n, (_, xs, ys) in enumerate(blocks):
        for x, k in xs.items():
            votes[k] = [
                sorted(ys[y] for y in r["pairs"][x]) for r in replies[n * 2 : n * 2 + 2]
            ]
    return dict(
        exact=literal,
        votes=votes,
        compared_pairs=sum(len(x) * len(y) for _, x, y in blocks),
        calls=sorted(t.log.values(), key=lambda r: r["job"]),
    )


def accept(align):
    accepted = dict(align["exact"])
    proposals = {
        k: v[0] for k, (v, w) in align["votes"].items() if len(v) == 1 and v == w
    }
    for k, target in proposals.items():
        if (
            sum(target in x or target in y for x, y in align["votes"].values()) == 1
            and target not in accepted.values()
        ):
            accepted[k] = target
    return accepted


def describe(root, rows):
    s = read(checked(root, "study.json"))
    horizon = (date.fromisoformat(s["end"]) - date.fromisoformat(s["start"])).days + 1
    coverage = read(checked(root, "coverage.json"))
    audit = read(checked(root, "audit.json"))

    def tally(tag):
        return sum(r[tag] == "True" for r in rows.values())

    def median(tag):
        return statistics.median(float(r[tag]) for r in rows.values())

    edge = [r for r in audit["edges"] if r["uses"]]
    flags = (
        read(checked(root, "effects.json"))
        if (root / "effects.json").exists()
        else None
    )
    extra = {}
    if flags:
        outcomes = [r for r in flags.values() if r["group"] == "outcome"]
        extra = dict(
            eligible=sum(
                r["comparison"] == "comparable" and r["usable"] for r in outcomes
            ),
            comparison_check=sum(r["comparison"] == "check" for r in outcomes),
            definition=sum(r["comparison"] == "definition" for r in outcomes),
            opposite=sum(r["opposite"] for r in outcomes),
            cumulative=sum(r["kind"] == "by" for r in outcomes),
            timed=sum(bool(r["timing"]) for r in outcomes),
            signed_time=sum(
                bool(r["timing"]) and r["timing"]["high"] * r["timing"]["low"] > 0
                for r in outcomes
            ),
            strict_misses=sum(r["either"] == 0 for r in outcomes),
        )
    return dict(
        workers=read(root / "complete.json")["workers"],
        tests=len(rows),
        families=len({r["family"] for r in rows.values()}),
        usable=tally("usable"),
        pivotal=tally("pivotal"),
        decision=tally("decision"),
        bad_time=tally("bad_timing"),
        apt=tally("apt_timing"),
        through_final_day=sum(int(r["end"]) == horizon for r in rows.values()),
        median_seat_spread_pp=median("spread_pp"),
        active_links=len(edge),
        disconnected=len(coverage["disconnected"]),
        adjustments=len(audit["edits"]),
        **extra,
    )


def report(a, b, align):
    rows = []
    for i, j in accept(align).items():
        x, y = a[i], b[j]
        require(window(x) == window(y), "Incompatible window")
        row = dict(
            v03=i,
            v04=j,
            method="literal" if i in align["exact"] else "both",
            usable_both=x["usable"] == y["usable"] == "True",
        )
        for field in ("scenario_pct", "comparison_pct", "change_pp"):
            row[field] = [float(r[field]) for r in (x, y)]
        rows.append(row)
    return dict(
        matches=rows,
        disagreements=sum(u != v for u, v in align["votes"].values()),
        median_abs_gap_pp=statistics.median(
            abs(r["scenario_pct"][0] - r["scenario_pct"][1]) for r in rows
        )
        if rows
        else None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["earlier", "later", "work", "dest"]:
        parser.add_argument(name, type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    s = spec(args.earlier, args.later)
    a, b = catalog(args.earlier), catalog(args.later)
    work = args.work / "alignment"
    work.mkdir(parents=True, exist_ok=True)
    if not (work / "study.json").exists():
        write(work / "study.json", s)
    require(read(work / "study.json") == s, "Changed comparison")
    align = match(Team(work, live=args.live), a, b)
    data = dict(
        v03=describe(args.earlier, a),
        v04=describe(args.later, b),
        **report(a, b, align),
    )
    args.dest.mkdir(parents=True, exist_ok=True)
    for title, output in [("alignment", align), ("comparison", data)]:
        p = args.dest / (title + ".json")
        if not p.exists():
            write(p, output)
        require(read(p) == output, "Changed " + title)
    print(json.dumps(dict(data, matches=len(data["matches"])), indent=2))


if __name__ == "__main__":
    main()
