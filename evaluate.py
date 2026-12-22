"""Small offline regression set for the public search tool and its citations."""
import asyncio
import json
import tempfile
from pathlib import Path

from typing import TYPE_CHECKING

if not TYPE_CHECKING and __package__:
    from .index import build
    from .server import create_server
else:
    from index import build
    from server import create_server

ROOT = Path(__file__).resolve().parent
# Hand-labeled first results. None means the query should have no matches.
CASES = [
    ('"our pricing"', "b2b", ("demo-b2b-001", 1)),
    ('"our pricing"', "b2c", ("demo-b2c-001", 1)),
    ("scanners offline", "all", ("demo-b2b-001", 2)),
    ("procurement", "all", ("demo-b2b-002", 1)),
    ('"retention policy"', "all", ("demo-b2b-002", 3)),
    ("import errors", "all", ("demo-b2b-003", 3)),
    ("too expensive", "all", ("demo-b2c-001", 2)),
    ('"next steps"', "all", ("demo-b2c-002", 1)),
    ("workshop seats", "all", ("demo-b2c-003", 1)),
    ("procurement", "b2c", None),        # excluded domain
    ('"policy retention"', "all", None),  # reversed phrase
    ("pricing scanners", "b2b", None),    # different lines
    ("helicopter", "all", None),          # absent term
]


async def evaluate(path):
    calls = {}
    for line in (ROOT / "demo/calls.jsonl").read_text(encoding="utf-8").splitlines():
        call = json.loads(line)
        calls[call["id"]] = call["transcript"].splitlines()

    server = create_server(path, 8000)
    hits = negatives = false_positives = verified = 0
    failures = []
    for query, domain, expected in CASES:
        _, data = await server.call_tool("search", {"query": query, "domain": domain})
        rows = data["results"]
        actual = (rows[0]["id"], rows[0]["line"]) if rows else None
        if expected is None:
            negatives += 1
            false_positives += bool(rows)
        elif actual == expected:
            hits += 1
        if actual != expected:
            failures.append(f"{query!r} ({domain}) expected {expected}, got {actual}")
        for row in rows:
            source = calls.get(row["id"], [])
            number = row["line"]
            if not 1 <= number <= len(source) or source[number - 1] != row["text"]:
                failures.append(f"Invalid citation for {query!r} at {row['id']} line {number}")
            else:
                verified += 1

    print(f"Correct first results {hits}/{len(CASES) - negatives}")
    print(f"Negative queries with results {false_positives}/{negatives}")
    print(f"Verified citations {verified}")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        database = Path(tmp) / "evaluation.sqlite3"
        build(database, demo=True)
        asyncio.run(evaluate(database))
