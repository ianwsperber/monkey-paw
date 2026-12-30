"""Rebuild test-only Cuba numbers and expected digests from immutable archived outputs."""

import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def fixture(base):
    def read(p):
        return json.loads(p.read_text())

    fresh = base / "2026-12-28-cuba-xhigh"
    first = base / "2026-12-28/current"
    results = {}
    for label, folder in [
        ("original", first),
        ("matched", fresh / "matched/current"),
        ("fresh", fresh / "fresh/current"),
    ]:

        def get(name):
            return read(folder / (name + ".json"))

        audit = get("audit")
        book = dict(requires=[], same=[], excludes=[], earliest={}, totals={})
        rows = {}
        for i, q in get("questions").items():
            rows[i] = {k: q[k] for k in ["kind", "start", "end"]}
        ids = list(rows)
        for tag, a, b, _ in audit["before"]:
            if tag == "earliest":
                book[tag][a] = b
            elif label == "fresh" and (a, b) == (ids[4], ids[49]):
                book["totals"][b] = [a]
            else:
                book[tag].append([a, b])
        prices = get("prices")
        for k, q in rows.items():
            r = prices[k]
            q.update(
                p=r["p"],
                ends=r["ends"] or [q["end"]],
                mass=r["mass"][:-1] if r["mass"] else [r["p"]],
            )
        edges = [
            {k: e[k] for k in ("source", "target", "factor", "lag")}
            for e in get("network")
        ]
        with np.load(folder / "worlds.npz", allow_pickle=False) as z:
            hashes = {
                k: hashlib.sha256(z[k].astype("<i2").tobytes()).hexdigest() for k in ids
            }
        paths = get("paths")
        sig = get("signals")
        sp = (
            read(fresh / "supplement/current/prices.json")
            if label == "fresh"
            else prices
        )
        original_ids = list(read(first / "questions.json"))
        marg = {
            i: [v["yes"] / 100 for v in sp[original_ids[int(i[1:])]]["providers"]]
            for i in sig
        }
        for j in next(iter(sig.values()))["estimates"]:
            marg[j] = [
                v / 100
                for v in (
                    [m["year_leadership"] for m in paths["models"]]
                    if j == "escalation"
                    else paths["comparisons"][j]["providers"]
                )
            ]
        results[label] = dict(
            rows=rows,
            book=book,
            edges=edges,
            expected=hashes,
            stats=audit["edges"],
            prior=marg,
            updates={k: r["estimates"] for k, r in sig.items()},
            paths=[dict(month=m["month"], tests=m["tests"]) for m in paths["models"]],
            conditional={i: r["conditional"] for i, r in paths["comparisons"].items()},
        )
    return results


if __name__ == "__main__":
    data = fixture(ROOT / "local/legacy/outputs")
    (ROOT / "tests/cuba.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n"
    )
