"""Deterministic lexical retrieval benchmark. No downloads or customer records."""

import argparse
import asyncio
import json
import math
import platform
import sqlite3
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from statistics import mean
from time import perf_counter

from typing import TYPE_CHECKING

if not TYPE_CHECKING and __package__:
    from .index import build
    from .server import create_server
else:
    from index import build
    from server import create_server

SECTORS = """aviation automotive banking biotech construction dental education energy
farming freight grocery hardware hospitality insurance logistics manufacturing medical
mining publishing retail software telecom tourism utilities""".split()
TOPICS = {
    "annual pricing": "yearly cost",
    "data retention": "record storage",
    "contract renewal": "extension terms",
    "delivery window": "shipping dates",
    "training budget": "education funds",
}


def fixture(path: Path) -> tuple[dict[str, list[str]], list[tuple[str, str, set[str]]]]:
    sources: dict[str, list[str]] = {}
    cases = []
    with path.open("w", encoding="utf-8") as stream:
        for i, sector in enumerate(SECTORS):
            domain = "b2b" if i % 2 == 0 else "b2c"
            for j, (topic, alternative) in enumerate(TOPICS.items()):
                relevant = set()
                for k in range(20):
                    key = f"call-{i:02}-{j}-{k:02}"
                    # Five phrase matches, a paraphrase, then cross-line distractors.
                    if k < 6:
                        relevant.add(key)
                        request = topic if k < 5 else alternative
                        lines = [
                            f"Buyer: Our {sector} team needs {request} details.",
                            f"Rep: I will follow up in {k + 1} days.",
                        ]
                    else:
                        lines = [
                            f"Buyer: We work in {sector}.",
                            f"Rep: Shall we review {topic} on day {k}?",
                        ]
                    if k % 2:
                        lines.insert(0, "")
                    sources[key] = lines
                    stream.write(
                        json.dumps(
                            dict(id=key, domain=domain, transcript="\n".join(lines))
                        )
                        + "\n"
                    )
                cases.append((f'{sector} "{topic}"', domain, relevant))
            # A synonym absent from the corpus still has six relevant calls.
            cases.append(
                (
                    f'{sector} "yearly fee"',
                    domain,
                    {f"call-{i:02}-0-{k:02}" for k in range(6)},
                )
            )
            cases.append(
                (
                    f'{sector} "annual pricing"',
                    "b2c" if domain == "b2b" else "b2b",
                    set(),
                )
            )
    return sources, cases


def scores(ids: list[str], relevant: set[str]) -> tuple[float, float, float]:
    hits = len(set(ids[:5]) & relevant)
    rr = next((1 / rank for rank, key in enumerate(ids[:5], 1) if key in relevant), 0.0)
    return hits / 5, hits / len(relevant), rr


async def run(folder: Path, repeats: int) -> dict:
    path = folder / "calls.jsonl"
    db = folder / "bench.sqlite3"
    sources, cases = fixture(path)
    start = perf_counter()
    with redirect_stdout(StringIO()):
        build(db, jsonl=path, synthetic=True)
    build_time = perf_counter() - start
    app = create_server(db, 8000)
    timings: list[float] = []
    metrics = []
    citations = negatives = 0
    for sweep in range(repeats):
        for query, domain, relevant in cases:
            start = perf_counter()
            _, result = await app.call_tool(
                "search", dict(query=query, domain=domain, limit=5)
            )
            timings.append((perf_counter() - start) * 1000)
            rows = result["results"]
            ids = [r["id"] for r in rows]
            if len(ids) != len(set(ids)) or len(ids) > 5:
                raise ValueError(f"Duplicate or excess results for {query}")
            for row in rows:
                lines = sources[row["id"]]
                n = row["line"]
                if not (
                    1 <= n <= len(lines)
                    and lines[n - 1] == row["text"]
                    and row["domain"] == domain
                ):
                    raise ValueError(f"Invalid citation for {query}: {row}")
                citations += 1
            if relevant:
                score = scores(ids, relevant)
                if not sweep:
                    metrics.append(score)
                if '"yearly fee"' not in query and score[0] < 1:
                    raise ValueError(f"Lost an exact match for {query}: {ids}")
            elif rows:
                raise ValueError(f"Cross-domain result for {query}")
            elif not sweep:
                negatives += 1
    timings.sort()
    return dict(
        python=platform.python_version(),
        sqlite=sqlite3.sqlite_version,
        system=platform.system(),
        machine=platform.machine(),
        calls=len(sources),
        positives=len(metrics),
        negatives=negatives,
        verified_citations=citations,
        sweeps=repeats,
        searches=len(timings),
        database_bytes=db.stat().st_size,
        build_seconds=round(build_time, 3),
        **dict(
            zip(
                ("precision_at_5", "recall_at_5", "mrr_at_5"),
                [round(mean(col), 4) for col in zip(*metrics)],
            )
        ),
        latency_ms={
            f"p{p}": round(timings[math.ceil(len(timings) * p / 100) - 1], 3)
            for p in (50, 95, 99)
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    with tempfile.TemporaryDirectory() as temp:
        print(json.dumps(asyncio.run(run(Path(temp), args.repeats)), indent=2))
