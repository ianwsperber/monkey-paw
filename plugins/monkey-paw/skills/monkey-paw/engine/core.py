"""Shared validation and probability calculations."""

import calendar
import json
import math
import os
from contextlib import contextmanager
from datetime import date, timedelta
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@contextmanager
def output(path):
    # Publish a complete file or none at all, without replacing a frozen record.
    f = NamedTemporaryFile(dir=path.parent, prefix=".part-", delete=False)
    try:
        with f:
            yield f
        os.link(f.name, path)
    finally:
        os.unlink(f.name)


def write(path, data):
    with output(path) as f:
        f.write(
            (
                json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
            ).encode()
        )


def month_end(start, months):
    require(months > 0, "Months must be positive")
    year, index = divmod(start.year * 12 + start.month - 1 + months, 12)
    last = calendar.monthrange(year, index + 1)[1]
    if start.day > last:
        return date(year, index + 1, last)
    return date(year, index + 1, start.day) - timedelta(days=1)


def probability(x):
    require(
        type(x) in (int, float) and 0 <= x <= 1,
        "Probabilities must be numbers in [0,1]",
    )
    return x


def dump(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, sort_keys=True)


def cuts(n):
    # Keep the historical landmarks and refine long intervals for paired timing.
    step = max(30, math.ceil(n / 36))
    return sorted(
        {x for x in [1, 7, 30, 90, 180, 365, 730, n // 2, n] if 0 < x <= n}
        | set(range(step, n, step))
    )


def batches(items, size=10):
    keys = list(items)
    for i in range(0, len(keys), size):
        yield i, {k: items[k] for k in keys[i : i + size]}


def questions(rows, h):
    require(isinstance(rows, list) and rows, "Missing tests")
    for q in rows:
        a, b, k = q["start"], q["end"], q["kind"]
        require(
            type(a) is int
            and type(b) is int
            and 1 <= a <= b <= h
            and (k == "during" or (k == "at" and a == b) or (k == "by" and a == 1))
            and text(q["test"])
            and text(q["why"]),
            f"Invalid test {q}",
        )


def distribution(row, keys):
    require(
        row.keys() == set(keys)
        and math.isclose(sum(map(probability, row.values())), 1, abs_tol=1e-8),
        "Invalid distribution",
    )


def verify_fact(f, study):
    require(
        date.fromisoformat(f["date"]) <= date.fromisoformat(study["as_of"][:10])
        and urlsplit(f["url"]).scheme in ("https", "http")
        and urlsplit(f["url"]).hostname
        and not any(ch.isspace() for ch in f["url"])
        and text(f["fact"])
        and text(f["caveat"]),
        "Invalid fact",
    )


def joint(a, b, ratio):
    lo = max(0, a + b - 1)
    hi = min(a, b)
    for _ in range(60):
        j = (lo + hi) / 2
        if j * (1 - a - b + j) < ratio * (a - j) * (b - j):
            lo = j
        else:
            hi = j
    return (hi + lo) / 2


def reconcile_signals(prices, panels):
    """Fit each reviewer's odds ratios to that reviewer's marginals, then pool joint mass."""
    result = {}
    for i, rows in panels[0].items():
        a = prices[i]
        result[i] = {}
        for k in rows:
            b = prices[k]
            ratios = [r[i][k]["ratio"] for r in panels]
            z = sum(joint(x, y, v) for x, y, v in zip(a, b, ratios))
            result[i][k] = dict(
                chance=sum(a) / 2,
                prior=sum(b) / 2,
                ratios=ratios,
                yes=z / sum(a) if sum(a) > 0 else None,
                no=(sum(b) - z) / (2 - sum(a)) if sum(a) < 2 else None,
            )
    return result


def pool_paths(weights, conditional):
    """Equal prior reviewer weight, posterior weight proportional to branch mass."""
    marginals = [sum(p * x for p, x in zip(w, c)) for w, c in zip(weights, conditional)]
    cells = []
    for col, est in zip(zip(*weights), zip(*conditional)):
        cells.append(
            sum(w * x for w, x in zip(col, est)) / sum(col) if sum(col) else None
        )
    return marginals, cells


def words(v):
    require(
        text(v) and len(v.split()) >= 3,
        "Expected an explanation of at least three words",
    )


def normalized(s):
    return " ".join(s.casefold().split()).rstrip(" .?")


def test_key(q):
    return (normalized(q["test"]), q["kind"], q["start"], q["end"])


def validate_tests(rows, h, n=None):
    questions(rows, h)
    if n is not None:
        require(len(rows) == n, f"Expected exactly {n} questions")
    require(
        len(set(map(test_key, rows))) == len(rows), "Repeated test in one submission"
    )
    for q in rows:
        words(q["test"])
        words(q["why"])


def clocks(h):
    """Widen the observation spacing, retaining actual week/month landmarks."""
    require(2 <= h < 32767, "Need at least two observable days and fewer than 32767")
    day = min(30, max(1, h // 3))
    steps = {min(7, max(1, day // 4)), day, h}
    for d in [7, 30, 90, 180]:
        if d < h:
            steps.add(d)
    d = 365
    while d < h:
        steps.add(d)
        d *= 2
    return sorted(steps), day


def reminders(h):
    if h < 5:
        return list(range(1, h + 1))
    out = [0]
    for i in range(1, 5):
        out.append(
            max(out[-1] + 1, min(round(math.expm1(math.log1p(h) * i / 5)), h - 5 + i))
        )
    return out[1:] + [h]


def describe(q):
    return {k: q[k] for k in ("kind", "start", "end", "test")}


def exact(d, expected):
    require(
        isinstance(d, dict) and set(d) == set(expected),
        "Expected exactly these IDs " + str(list(expected)),
    )


def combine(rows, q):
    prices = [probability(v["yes"]) for v in rows]
    result = dict(
        **describe(q),
        p=sum(prices) / 2,
        spread=abs(prices[0] - prices[1]),
        providers=rows,
        alternative=sum(probability(v["base"]) for v in rows) / 2,
    )
    result.update(ends=[q["end"]], mass=[result["p"]])
    if (
        q["kind"] == "by"
        and result["p"]
        and all(v["first"] is not None or v["yes"] == 0 for v in rows)
    ):
        ends = cuts(q["end"])
        result.update(
            ends=ends,
            mass=[
                sum(
                    v["yes"] * v["first"][j] / sum(v["first"]) for v in rows if v["yes"]
                )
                / 2
                for j in range(len(ends))
            ],
        )
    return result
