"""Execute a full study or replay its isolated calls without contacting providers."""

import argparse
import fcntl
import os
import uuid
from datetime import date, datetime
from pathlib import Path

import deliver
import discovery
import effects
import forecast
import magnitude
import numpy as np
import review
import worlds
from core import (
    clocks,
    describe,
    dump,
    month_end,
    normalized,
    output,
    read,
    require,
    test_key,
    text,
    validate_tests,
    words,
    write,
)
from team import Team, digest


def new(args):
    end = args.end or month_end(args.start, args.months)
    clocks((end - args.start).days + 1)
    cutoff = args.as_of
    if "T" in cutoff:
        require(
            datetime.fromisoformat(cutoff.replace("Z", "+00:00")).tzinfo is not None,
            "Provide a timezone for intraday cutoffs",
        )
    else:
        date.fromisoformat(cutoff)
    require(date.fromisoformat(cutoff[:10]) <= args.start, "Evidence after onset")
    require(
        all(text(x) for x in [args.event, args.alternative, *args.focus])
        and normalized(args.event) != normalized(args.alternative),
        "Specify a distinct comparison",
    )
    return create(
        args,
        dict(
            event=args.event,
            alternative=args.alternative,
            focus=args.focus,
            start=str(args.start),
            end=str(end),
            as_of=cutoff,
        ),
    )


def create(args, details):
    seat = [args.provider, args.model]
    require(
        text(args.model) and bool(args.collaborator) == bool(args.collaborator_model),
        "Supply a current model ID and pair collaborator with its model",
    )
    key = uuid.uuid4().hex
    root = Path("studies") / key
    root.mkdir(parents=True, exist_ok=False)
    s = dict(
        protocol="full-0.4",
        id=key,
        team=[
            seat,
            [args.collaborator, args.collaborator_model] if args.collaborator else seat,
        ],
        effort=args.effort,
        **details,
    )
    write(root / "study.json", s)
    print(root, flush=True)
    return root


def simulate(t, prices, links, book, prefix):
    raw, reviewed, audit = worlds.calculate(
        prices, [e for e in links if e["keep"]], book
    )
    for mode, hits in [("raw", raw), ("reviewed", reviewed)]:
        path = t.root / (prefix + mode + ".npz")
        t.files.add(path.name)
        if path.exists():
            with np.load(path, allow_pickle=False) as saved:
                require(
                    set(hits) == set(saved)
                    and all(np.array_equal(saved[k], v) for k, v in hits.items()),
                    "Simulation mismatch " + mode,
                )
        else:
            require(t.live, "Missing simulated worlds")
            with output(path) as f:
                np.savez_compressed(f, **hits)
    t.save(prefix + "audit", audit)
    return (raw, reviewed), audit


def challenge(t, d, items, links, prices, ratings, audit):
    ids = t.blind(items, "challenge")
    reverse = {k: i for i, k in ids.items()}

    def validate(r):
        for field in ("open", "focused", "recursion", "disagreement", "limits"):
            words(r[field])
        require(isinstance(r["gaps"], list), "Supply all missing testable consequences")
        if r["gaps"]:
            validate_tests(r["gaps"], t.h)

    jobs = t.pair(
        "challenge",
        "Challenge completeness. Inspect early and late pivotal outcomes, both answers, third-party reactions, feedback, disconnected nodes, dates, pricing disagreement and weak evidence. Separate open and focused discovery. List all material missing tests as gaps or [] when none. "
        + discovery.RULES
        + ' Return {"open":"coverage and omissions","focused":"coverage or no direction","recursion":"changes under opposite decisions","disagreement":"causal and pricing gaps","limits":"unresolved evidence","gaps":['
        + discovery.Q
        + "]}.",
        dict(
            focus=t.s["focus"],
            evidence=d["background"],
            tests={
                i: dict(
                    **describe(items[k]),
                    p=prices[k]["p"],
                    alternative=prices[k]["alternative"],
                    spread=prices[k]["spread"],
                    pivotal=ratings[k]["pivotal"],
                    gap_pp=prices[k].get("gap_pp"),
                )
                for i, k in ids.items()
            },
            links=[
                [reverse[e["source"]], reverse[e["target"]], e["uses"]]
                for e in audit["edges"]
            ],
        ),
        validate,
    )
    known = {test_key(q): k for k, q in items.items()}
    extra = {}
    disposition = {}
    for s, job in enumerate(jobs):
        for j, q in enumerate(job["gaps"]):
            k = f"gap-{s}-{j}"
            if test_key(q) not in known:
                extra[k] = q
                known[test_key(q)] = k
            disposition[k] = known[test_key(q)]
    t.save("challenge", dict(reviews=jobs, disposition=disposition))
    return extra


def pipeline(t):
    if "matched" in t.s:
        t.files.update(["reference.json", "frozen.json"])
        frozen = read(t.root / "frozen.json")
        require(digest(dump(frozen)) == t.s["matched"], "Changed matched inputs")
        lists = frozen["recall"]
        measures = frozen["measures"]
        d, p, items, ratings, links, book = [
            frozen[k]
            for k in ("discovery", "panel", "items", "quality", "network", "rules")
        ]
    else:
        lists = effects.sample(t)
        d = discovery.discover(t)
        p = discovery.plan(t, d)
        items = discovery.explore(t, d, p)
    bg = d["background"]
    initial = {k: q for k, q in items.items() if not k.startswith("gap-")}
    effects.cold(t, {**initial, **effects.panel_questions(t, p)}, "initial-")
    paths = forecast.panel(t, p, bg)
    if "matched" not in t.s:
        ratings = review.quality(t, items, "initial-")
        prices = forecast.direct(t, items, bg, "initial-", paths)
        links, book = review.graph(t, items, prices, "initial-")
        arrays, audit = simulate(t, prices, links, book, "initial-")
        extra = challenge(t, d, items, links, prices, ratings, audit)
        if extra:
            items.update(extra)
            ratings.update(review.quality(t, extra, "extension-"))
            effects.cold(t, extra, "extension-")
            prices.update(forecast.direct(t, extra, bg, "extension-", paths))
            links, book = review.graph(t, items, prices, "extended-")
            arrays, audit = simulate(t, prices, links, book, "extended-")
        measures = magnitude.design(t, items, bg)
    else:
        prices = forecast.direct(
            t,
            initial,
            bg,
            "initial-",
            paths,
        )
        extra = {k: q for k, q in items.items() if k.startswith("gap-")}
        if extra:
            effects.cold(t, extra, "extension-")
            prices.update(forecast.direct(t, extra, bg, "extension-", paths))
        arrays, audit = simulate(t, prices, links, book, "matched-")
    t.save("prices", prices)
    t.save("audit", audit)
    t.save("quality", ratings)
    t.save("network", links)
    effects.compare(
        t,
        p,
        paths,
        prices,
        ratings,
        lists,
        frozen["recall_matches"] if "matched" in t.s else None,
    )
    if "matched" not in t.s:
        t.save(
            "frozen",
            dict(
                discovery=d,
                recall=lists,
                measures=measures,
                recall_matches=read(t.root / "recall-matches.json"),
                panel=p,
                items=items,
                quality=ratings,
                network=links,
                rules=book,
            ),
        )
    magnitude.estimate(t, measures, items, bg)
    deliver.build(t, d, p, paths, prices, ratings, links, arrays, audit)
    print(
        f"Verified {len(t.log)} calls and {len(prices)} exploratory tests in {t.root}",
        flush=True,
    )


def execute(root, live, parallel):
    t = Team(root, live, parallel)
    if not live:
        require((root / "complete.json").exists(), "No completion record")
        pipeline(t)
    else:
        lock = root / ".running"
        with lock.open("a+") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError(
                    "Another process is already running this study"
                ) from None
            f.truncate(0)
            f.write(str(os.getpid()))
            f.flush()
            try:
                pipeline(t)
            finally:
                lock.unlink(missing_ok=True)


def match(args):
    # Never copy estimates into worker prompts. Freeze the same data and blind order.
    execute(args.source, False, args.parallel)
    s = read(args.source / "study.json")
    frozen = read(args.source / "frozen.json")
    fields = {
        k: s[k] for k in ("event", "alternative", "focus", "as_of", "start", "end")
    }
    folder = create(
        args, dict(**fields, matched=digest(dump(frozen)), seed=s.get("seed", s["id"]))
    )
    write(folder / "frozen.json", frozen)
    write(folder / "reference.json", read(args.source / "prices.json"))
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("run", "resume", "check", "match"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--parallel", type=int, default=8)
        if name != "check":
            cmd.add_argument(
                "--live",
                action="store_true",
                required=True,
                help="Dispatch missing provider calls",
            )
        if name in ("match", "run"):
            cmd.add_argument("--provider", choices=["codex", "claude"], required=True)
            cmd.add_argument("--model", required=True)
            cmd.add_argument(
                "--effort",
                choices=["low", "medium", "high", "xhigh", "max"],
                default="high",
            )
            cmd.add_argument("--collaborator", choices=["codex", "claude"])
            cmd.add_argument("--collaborator-model")
        if name == "run":
            cmd.add_argument("--event", required=True)
            cmd.add_argument("--as-of", required=True)
            cmd.add_argument("--start", type=date.fromisoformat, required=True)
            horizon = cmd.add_mutually_exclusive_group(required=True)
            horizon.add_argument("--months", type=int)
            horizon.add_argument("--end", type=date.fromisoformat)
            cmd.add_argument("--focus", action="append", default=[])
            cmd.add_argument("--alternative", required=True)
        else:
            cmd.add_argument("source", type=Path)
    args = parser.parse_args()
    require(args.parallel > 0, "Positive concurrency required")
    root = (
        new(args)
        if args.action == "run"
        else match(args)
        if args.action == "match"
        else args.source
    )
    execute(root, args.action != "check", args.parallel)


if __name__ == "__main__":
    main()
