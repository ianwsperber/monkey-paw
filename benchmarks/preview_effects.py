"""Render a small, explicitly synthetic demonstration with the production calculator and UI."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "plugins/monkey-paw/skills/monkey-paw/engine"
sys.path.insert(0, str(ENGINE))
from effects import displacement, shortlist, summarize


def build():
    # Fixed stress cases with opposing signs, misses, a zero denominator and a timing reversal.
    cases = [
        (
            "The first cargo shipment reaches the destination terminal.",
            [0.02, 0.12, 0.28, 0.27, 0.11],
            [0.10, 0.42, 0.26, 0.08, 0.04],
            0.86,
            31,
            0,
        ),
        (
            "An inland rail operator opens a new freight route.",
            [0, 0.01, 0.02, 0.04, 0.06],
            [0, 0, 0, 0.01, 0.01],
            0.03,
            0,
            0,
        ),
        (
            "A carrier files an insurance claim for the month-long closure.",
            [0, 0.08, 0, 0, 0],
            [0, 0, 0, 0, 0],
            0.12,
            12,
            0,
        ),
        (
            "A manufacturer temporarily stops production.",
            [0, 0.08, 0.12, 0.04, 0.01],
            [0, 0.05, 0.10, 0.04, 0.03],
            0.1,
            14,
            0.06,
        ),
        (
            "A competing terminal receives at least 100 diverted containers.",
            [0.02, 0.06, 0.18, 0.1, 0.04],
            [0, 0.01, 0.03, 0.04, 0.02],
            0.15,
            4,
            0,
        ),
    ]
    rows = {}
    for n, (q, event, base, prior, hits, spread) in enumerate(cases):
        key = f"q{n}"
        a, b = sum(event), sum(base)
        v = dict(
            test=q,
            kind="by",
            start=1,
            end=365,
            p=a,
            alternative=b,
            providers=[dict(yes=a + delta, base=b) for delta in (spread, -spread)],
        )
        votes = [dict.fromkeys(range(hits))] * 2
        item = summarize(
            v,
            [prior] * 2,
            votes,
            36,
            "outcome",
            "definition" if n == 2 else "comparable",
            displacement([1, 7, 30, 90, 365], event, base),
        )
        rows[key] = dict(item, pivotal=n in (0, 3), usable=True, family=key)
    measures = dict(
        m0=dict(
            id="q4",
            quantity="Containers diverted to the competing terminal over the year",
            unit="containers",
            estimates=[
                dict(
                    scenario=[130, 0, 65, 380],
                    alternative=[42, 0, 15, 95],
                    why="Illustrative estimates from the first seat.",
                ),
                dict(
                    scenario=[110, 0, 60, 290],
                    alternative=[38, 0, 12, 110],
                    why="Illustrative estimates from the second seat.",
                ),
            ],
            scenario=120,
            alternative=40,
            change=80,
        )
    )
    d = dict(
        effects=rows,
        highlights=shortlist(rows),
        quantities=dict(measures=measures, focus={}),
        focus=[],
        alternative="The shipping route stays open. All starting conditions are otherwise identical.",
    )
    view = ENGINE / "view"
    template = (view / "index.html").read_text()
    head = (
        template.split("<nav")[0]
        .replace(
            "/*STYLE*/",
            (view / "tokens.css").read_text() + (view / "components.css").read_text(),
        )
        .replace("Monkey Paw · Forecast", "Monkey Paw · Illustrative effects")
    )
    body = template[
        template.index('<section class="iws-new" id="effects">') : template.index(
            '<section class="iws-row iws-new" id="signals">'
        )
    ]
    js = (view / "view.js").read_text()
    script = js[: js.index("put('event'")] + js[js.index("function showEffects()") :]
    return (
        head
        + """<header class="iws-row"><div class="iws-tile iws-main"><h2>Monkey Paw · Illustrative data</h2>
    <p>Suppose a route closes for one month. The five outcomes below use invented numbers to demonstrate the one-year comparison. No research was run for this preview.</p></div></header>"""
        + body
        + "</main><script>const D="
        + json.dumps(d)
        + ";\n"
        + script
        + "</script></body></html>"
    )


if __name__ == "__main__":
    path = ROOT / "dist/monkey-paw-effects.html"
    path.parent.mkdir(exist_ok=True)
    path.write_text(build())
