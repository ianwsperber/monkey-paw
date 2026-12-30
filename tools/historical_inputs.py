"""Rebuild the numeric and blinded historical fixtures from the original private archive."""

import argparse
import hashlib
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/monkey-paw/skills/monkey-paw/engine"))
import effects
from core import read, require, write
from team import Team

LEGACY = ROOT / "local/legacy/backtests/benchmark"
WORK = ROOT / "local/chip-comparison/coders"
PUBLIC = ROOT / "benchmarks/surprise"
CASES = ("artemis", "cup", "fomc", "iran", "midterms", "oscars", "sanriku", "superbowl")


def checked(case):
    root = LEGACY / "cases" / case
    lock = read(root / "forecasts/lock.json")
    for name, sha in lock.items():
        path = LEGACY / name
        require(
            hashlib.sha256(path.read_bytes()).hexdigest() == sha,
            "Snapshot mismatch " + name,
        )
        if path.parent.name == "forecasts" and path.stem not in ("runs", "combined"):
            r = read(path)
            require(
                r["model"] == "claude-opus-4-6"
                and not any([r["tools"], r["mcp"], *r["serverTools"].values()]),
                "Expect offline frozen forecaster",
            )
    return root


def blind(case, live):
    src = checked(case)
    dates = read(src / "case.json")
    root = WORK / case
    root.mkdir(parents=True, exist_ok=True)
    spec = dict(
        id=case,
        protocol="full-0.4",
        event=dates["event"] + " " + dates["horizon"],
        as_of=dates["start"],
        start=dates["start"],
        end=dates["end"],
        team=[["codex", "gpt-6.3-astra"]] * 2,
        effort="high",
    )
    if not (root / "study.json").exists():
        write(root / "study.json", spec)
    require(spec == read(root / "study.json"), "Changed study")
    t = Team(root, live=live, parallel=4)
    questions = read(src / "questions.json")
    # Standardize the envelope only. Literal dates and definitions stay in the wording.
    tests = {
        k: dict(test=q, kind="during", start=1, end=t.h) for k, q in questions.items()
    }
    prefix = src / "forecasts"
    labels = (
        ["search-open-1", "search-open-2"]
        if (prefix / "runs.json").exists()
        else ["direct-direct", "closed-open"]
    )
    lists = [read(prefix / (k + ".json"))["reply"]["questions"][:12] for k in labels]
    require(all(len(v) == 12 for v in lists), "Wrong number of proposals")
    matches = effects.match(t, tests, lists)
    return dict(
        premise=dates,
        lists=lists,
        questions=questions,
        votes=matches,
        records=sorted(t.log.values(), key=lambda v: v["job"]),
    )


def bank(case):
    src = checked(case)
    folder = src / "forecasts"
    if (folder / "runs.json").exists():
        p = read(folder / "runs.json")["prices"]
        direct, closed, archive = [
            p[k] for k in ("single", "structured", "structuredNotes")
        ]
    else:
        p = read(folder / "combined.json")
        direct, closed, archive = [
            p[k]["prices"] for k in ("direct", "closed", "archive")
        ]
    outcomes = read(src / "outcomes.json")
    require(
        outcomes.keys()
        == direct.keys()
        == closed.keys()
        == archive.keys()
        == read(src / "questions.json").keys(),
        "Mismatched tests",
    )
    families = {i: group[0] for group in read(src / "groups.json") for i in group}
    return {
        k: dict(
            direct=direct[k],
            closed=closed[k],
            archive=archive[k],
            family=families.get(k, k),
            outcome=y,
            reason=reason,
            sources=sources,
        )
        for k, (y, reason, sources) in outcomes.items()
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    a = parser.parse_args()
    for name in CASES:
        checked(name)
    answers = {}
    for case in CASES:
        print(case, flush=True)
        answers[case] = blind(case, a.live)
    for filename, data in [
        ("recall", answers),
        ("rulings", {case: bank(case) for case in CASES}),
    ]:
        path = PUBLIC / (filename + ".json")
        if not path.exists():
            write(path, data)
        require(read(path) == data, "Changed fixture")

    # Include the fourth arm where it exists, for the same-information check.
    controls = {}
    for case in CASES:
        src = checked(case)
        notes = read(src / "archive.json")
        require(
            all(
                date.fromisoformat(n["date"])
                < date.fromisoformat(answers[case]["premise"]["start"])
                for n in notes
            ),
            "Late evidence",
        )
        runs = src / "forecasts/runs.json"
        controls[case] = dict(
            notes=notes,
            single_notes=read(runs)["prices"]["singleNotes"] if runs.exists() else None,
        )
    target = PUBLIC / "controls.json"
    if not target.exists():
        write(target, controls)
    require(read(target) == controls, "Changed controls")
