"""Protected open and systematic discovery, then a separate defining-outcome exercise."""

from pathlib import Path

from core import (
    batches,
    describe,
    exact,
    normalized,
    read,
    reminders,
    require,
    text,
    validate_tests,
    verify_fact,
    words,
)

DOMAINS = read(Path(__file__).with_name("domains.json"))
Q = '{"test":"observable public binary criterion with scope and threshold","kind":"by","start":1,"end":1,"why":"timing and mechanism"}'
RULES = """Use cumulative by (start=1), point-in-time at (start=end) or explicit interval during. Use integer days. The observation cutoff differs from publication lag. Prefer tests observable on the same dates with or without the opening. Avoid requiring attribution. Include defining decisions AND outcomes, consequential tails, surprises, substitutions and feedback. No odds."""
FACT = '{"date":"YYYY-MM-DD","url":"https://...","fact":"specific observation","caveat":"limits on transfer"}'
PAIR = """Find unexpected consequential mechanism and endpoint pairs. Consider third parties, constraints, reversals, restraint and what could break the link. Give a dated binary cause and later dated binary effect. No odds. Return {"pairs":[{"cause":"dated cause","effect":"later endpoint","mechanism":"specific link","falsifier":"observable check"}]}."""


def checked_pairs(r):
    require(isinstance(r["pairs"], list) and r["pairs"], "Empty surprise search")
    for x in r["pairs"]:
        for k in ("cause", "effect", "mechanism", "falsifier"):
            words(x[k])


def discover(t):
    jobs = []

    def evidence(r, n=8):
        require(
            isinstance(r["facts"], list)
            and len({normalized(f["fact"]) for f in r["facts"]}) >= n,
            "Missing distinct observations",
        )
        for f in r["facts"]:
            verify_fact(f, t.s)

    def search(name, seat, n, rule, data):
        task = (
            f"Generate exactly {n} distinct consequential questions. {RULES} {rule} "
            + 'Return {"questions":['
            + Q
            + "]}."
        )

        def validate(r):
            validate_tests(r["questions"], t.h, n)
            if name in ("free", "soft"):
                previous = {normalized(q["test"]) for q in data}
                require(
                    not any(normalized(q["test"]) in previous for q in r["questions"]),
                    "Repeated an earlier question",
                )

        return (
            name,
            seat,
            task,
            data,
            validate,
        )

    for seat in range(2):
        jobs += [
            search(
                "open", seat, 10, "Choose useful questions and deadlines freely.", None
            ),
            search(
                "audit",
                seat,
                len(DOMAINS),
                "Choose one consequential subtopic and relevant actors for each domain in supplied order.",
                list(DOMAINS.values()),
            ),
        ]
        task = (
            'Verify eight material facts using dated primary sources or reliable reporting, including base rates and contrary evidence. Return {"facts":['
            + FACT
            + "]}. "
        )
        jobs.append(
            (
                "evidence",
                seat,
                task
                + (
                    "Check the opening, triggers, implementation and baseline."
                    if not seat
                    else "Emphasize international, economic and civilian exposure."
                ),
                None,
                evidence,
                True,
            )
        )

    def focused(r):
        evidence(r, 1)
        words(r["analysis"])
        validate_tests(r["questions"], t.h)

    for i, focus in enumerate(t.s["focus"]):
        for seat in range(2):
            jobs.append(
                (
                    f"focus-{i}",
                    seat,
                    "Research this direction and counterevidence. Estimate matched effects in the requested natural units, including timing, uncertainty and non-attainment. Include stable, observable milestones defined the same way in both worlds. For speed questions include cumulative by-tests for each relevant group through the horizon, even if the milestone might never be reached. For questions use these rules. "
                    + RULES
                    + ' Return {"analysis":"quantitative findings","facts":['
                    + FACT
                    + '],"questions":['
                    + Q
                    + "]}.",
                    dict(focus=focus, alternative=t.s["alternative"]),
                    focused,
                    True,
                )
            )
    results = t.wave(jobs)
    records = {(j[0], j[1]): r for j, r in zip(jobs, results)}
    facts = [f for seat in range(2) for f in records["evidence", seat]["facts"]]
    for arm, n, rule in [
        ("free", 10, "Explore missing consequences of opposite answers freely."),
        (
            "soft",
            6,
            f"Identify early and middle gaps with soft logarithmic markers {reminders(t.h)}. Follow natural milestones and later reversals. Keep full-horizon questions where appropriate. No temporal quotas.",
        ),
    ]:
        jobs = [
            search(
                arm,
                seat,
                n,
                "Add new observables only, never simply redate. " + rule,
                [
                    describe(q)
                    for (tag, s), r in records.items()
                    if seat == s and tag in ("open", "audit", "free")
                    for q in r["questions"]
                ],
            )
            for seat in range(2)
        ]
        for seat, r in enumerate(t.wave(jobs)):
            records[arm, seat] = r

    def pivot(r):
        require(r["pivots"], "Missing nominations")
        for x in r["pivots"]:
            for k in ("test", "yes", "no", "falsifier"):
                words(x[k])

    jobs = []
    for seat in range(2):
        jobs += [
            (
                "nominate",
                seat,
                'Independently nominate defining decisions AND outcomes. Include the next response on either branch, feedback and falsifiers. No probabilities. Return {"pivots":[{"test":"dated observation","yes":"response","no":"response","falsifier":"check"}]}.',
                facts,
                pivot,
            ),
            ("surprise", seat, PAIR, facts, checked_pairs),
        ]
    nom1, s1, nom2, s2 = t.wave(jobs)
    nominations = {f"n{i}": x for i, x in enumerate(nom1["pivots"] + nom2["pivots"])}
    inventory = {}
    focus_notes = []
    for seat in range(2):
        for tag in ["open", "audit", "free", "soft"] + [
            f"focus-{i}" for i in range(len(t.s["focus"]))
        ]:
            r = records[tag, seat]
            if tag.startswith("focus"):
                facts.extend(r["facts"])
                focus_notes.append(
                    dict(
                        direction=t.s["focus"][int(tag.split("-")[1])],
                        analysis=r["analysis"],
                        seat=seat,
                    )
                )
            for j, q in enumerate(r["questions"]):
                inventory[f"{'ab'[seat]}-{tag}-{j}"] = q
    evidence = {f"f{i}": v for i, v in enumerate(facts)}

    # Verify and freeze a separate brief. Keep forecast numbers and user predictions out.
    def check_brief(r):
        words(r["brief"])
        exact(r["review"], evidence)
        for v in r["review"].values():
            require(v["status"] in ("retain", "exclude"), "Invalid source decision")
            words(v["reason"])
        require(
            len(
                {
                    evidence[k]["url"]
                    for k, v in r["review"].items()
                    if v["status"] == "retain"
                }
            )
            >= 2,
            "Insufficient verified sources",
        )

    brief = t.call(
        "verify",
        0,
        'Check the premise, baseline and supplied URLs against primary evidence as of cutoff. Retain at least two distinct URLs if verifiable. Exclude unverified, stale or misleading claims. Give a concise source-grounded brief distinguishing existing conditions, hypothetical events and announcements from implementation. No forecasts. Return {"brief":"facts and limits","review":{"f0":{"status":"retain or exclude","reason":"verification or limitation"}}} for every ID.',
        evidence,
        check_brief,
        True,
    )
    background = dict(
        brief=brief["brief"],
        facts={
            k: v
            for k, v in evidence.items()
            if brief["review"][k]["status"] == "retain"
        },
    )
    return t.save(
        "discovery",
        dict(
            inventory=inventory,
            nominations=nominations,
            open_pairs=s1["pairs"] + s2["pairs"],
            background=background,
            focus=focus_notes,
            source_review=brief["review"],
        ),
    )


def plan(t, d):
    def validate(r):
        states = r["states"]
        require(
            isinstance(states, list)
            and len(states) == 4
            and len(set(map(normalized, states))) == 4,
            "Four distinct ordered states required",
        )
        require(all(map(text, states)), "Empty state")
        for x in [r["broad"], r["resolution"]]:
            words(x)
        validate_tests(r["targets"], t.h, 10)
        validate_tests(r["signals"], t.h, 5)
        require(
            max(q["end"] for q in r["signals"]) < min(q["end"] for q in r["targets"])
            and min(q["end"] for q in r["targets"]) > t.day,
            "Signals and checkpoint must precede targets",
        )
        exact(r["nominations"], d["nominations"])
        for x in r["nominations"].values():
            require(
                x["maps_to"]
                in ["other", "narrow", "broad", "third"]
                + [f"t{i}" for i in range(10)]
                + [f"s{i}" for i in range(5)],
                "Unknown panel mapping",
            )
            words(x["reason"])

    task = (
        f"""Design the independent defining-outcome panel. No odds. Specify two nested cumulative public events. State 1 is a narrow action or outcome. State 2 is any other qualifying broad event excluding state 1. State 3 is an important alternative without either. State 4 is the remainder, including restraint. State labels must apply at EACH day {t.days}. Give an inclusive broad test covering 1 and 2. Give precise public confirmation and continuity rules. Classify every nomination by mapping to narrow, broad, third, t0..t9, s0..s4 or other with reasons. Keep important tails. Select ten distinct consequential endpoint tests ending AFTER day {t.day} and five early public signal tests ALL ending before ALL endpoints. {RULES} """
        + 'Return {"states":["narrow","other broad","alternative","remaining"],"broad":"inclusive test","resolution":"verification rules","targets":['
        + Q
        + '],"signals":['
        + Q
        + '],"nominations":{"n0":{"maps_to":"narrow","reason":"reason for mapping"}}}.'
    )
    return t.save(
        "panel",
        t.call(
            "define",
            0,
            task,
            dict(nominations=d["nominations"], evidence=d["background"]),
            validate,
        ),
    )


def explore(t, d, p):
    jobs = [
        (
            f"branch-{i}",
            s,
            PAIR
            + " Assume this state at the checkpoint. Trace subsequent actions on both answers through the next actor and back.",
            dict(
                day=t.day,
                assume=v,
                ordered_states=p["states"],
                resolution=p["resolution"],
                background=d["background"],
            ),
            checked_pairs,
        )
        for i, v in enumerate(p["states"])
        for s in range(2)
    ]
    proposals = [("open", x) for x in d["open_pairs"]]
    for j, r in zip(jobs, t.wave(jobs)):
        proposals.extend((j[0], x) for x in r["pairs"])
    candidates = {f"p{i}": x for i, (_, x) in enumerate(proposals)}
    blind = t.blind(candidates, "surprises")
    inventory = [describe(q) for q in d["inventory"].values()]

    def jobs_for(n, chunk):
        def validate(r):
            exact(r["review"], chunk)
            for row in r["review"].values():
                require(
                    isinstance(row["votes"], str)
                    and len(row["votes"]) == 6
                    and set(row["votes"]) <= set("01"),
                    "Expected six binary votes",
                )
                words(row["why"])

        return [
            (
                f"screen-{n}",
                s,
                'Blindly evaluate each proposed pair against the inventory. Six binary digits in order for novelty, stakes, unexpectedness, transmission, resolvability, sensitivity. No likelihood cutoff. Return {"review":{"x0":{"votes":"111111","why":"specific assessment"}}}.',
                dict(
                    pairs={k: candidates[v] for k, v in chunk.items()},
                    inventory=inventory,
                ),
                validate,
            )
            for s in range(2)
        ]

    jobs = [j for n, b in batches(blind) for j in jobs_for(n, b)]
    screens = {k: [] for k in candidates}
    for r in t.wave(jobs):
        for k, x in r["review"].items():
            screens[blind[k]].append(x)
    t.save(
        "surprises",
        {
            k: dict(origin=proposals[i][0], pair=x, reviews=screens[k])
            for i, (k, x) in enumerate(candidates.items())
        },
    )
    # No untracked free-text veto. A material finding must become a test or map to one.
    leads = {
        **candidates,
        **{
            k: d["nominations"][k]
            for k, v in p["nominations"].items()
            if v["maps_to"] == "other"
        },
    }
    additions = {}

    def resolve(n, b):
        def validate(r):
            exact(r["decisions"], b)
            for k, row in r["decisions"].items():
                words(row["why"])
                if row["action"] == "add":
                    validate_tests(row["tests"], t.h)
                elif row["action"] == "covered":
                    require(row["id"] in d["inventory"], "Unknown existing ID")
                else:
                    require(
                        row["action"] == "defer"
                        and k in screens
                        and not any(x["votes"] == "111111" for x in screens[k]),
                        "Cannot discard a nominated or supported test",
                    )

        return (
            f"resolve-{n}",
            0,
            "For each proposal include missing material causes AND endpoints as dated tests. Reuse an existing ID if already covered. Defer only weak or unresolvable pairs with no all-positive vote. Never defer a pivot nomination. No probability threshold. "
            + RULES
            + ' Return {"decisions":{"p0":{"action":"add or covered or defer","id":"existing ID if covered","why":"reason","tests":['
            + Q
            + "]}}}.",
            dict(
                proposals=b,
                reviews={k: screens.get(k) for k in b},
                inventory={k: describe(v) for k, v in d["inventory"].items()},
            ),
            validate,
        )

    decisions = {}
    for r in t.wave(resolve(n, b) for n, b in batches(leads)):
        for k, row in r["decisions"].items():
            if row["action"] == "add":
                row["ids"] = []
                for i, q in enumerate(row["tests"]):
                    key = f"added-{k}-{i}"
                    additions[key] = q
                    row["ids"].append(key)
            decisions[k] = row
    t.save("dispositions", decisions)
    return {**d["inventory"], **additions}
