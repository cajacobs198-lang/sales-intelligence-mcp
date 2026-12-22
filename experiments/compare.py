"""CPU comparison of the MCP lexical tool, dense search and reciprocal rank fusion."""

import argparse
import asyncio
import csv
import hashlib
import json
import math
import os
import platform
import sqlite3
import tempfile
import urllib.request
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from statistics import mean
from time import perf_counter

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from benchmark import fixture
from index import build
from server import create_server, expression_for

HERE = Path(__file__).parent
REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
URL = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REV}"
FILES = {
    "onnx/model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}
MODES = ("bm25", "dense", "hybrid")


def prepare(folder, download):
    folder.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        path = folder / Path(name).name
        if not path.exists() and download:
            data = urllib.request.urlopen(
                f"{URL}/{name}?download=true", timeout=120
            ).read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Wrong digest: {name}")
            path.write_bytes(data)
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(
                f"Missing or invalid {path}. Run with --download in a clean cache."
            )


class Encoder:
    def __init__(self, folder):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        self.model = ort.InferenceSession(
            str(folder / "model.onnx"), opts, providers=["CPUExecutionProvider"]
        )
        self.tokens = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokens.enable_truncation(max_length=256)
        self.tokens.enable_padding()

    def encode(self, texts):
        batch = self.tokens.encode_batch(texts)
        mask = np.asarray([e.attention_mask for e in batch], dtype=np.int64)
        ids = np.asarray([e.ids for e in batch], dtype=np.int64)
        (states,) = self.model.run(
            None,
            {
                "input_ids": ids,
                "attention_mask": mask,
                "token_type_ids": np.zeros_like(ids),
            },
        )
        # Normalizing the masked sum is equivalent to normalizing its mean.
        pooled = (states * mask[..., None].astype(np.float32)).sum(axis=1)
        return pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)


def generate(path, suite):
    if suite == "scale":
        sources, cases = fixture(path)
        for q, domain, ids in cases:
            kind = (
                "wrong_segment"
                if not ids
                else "synonym"
                if "yearly fee" in q
                else "phrase"
            )
            yield (
                kind,
                q,
                domain,
                {
                    (key, next(n for n, s in enumerate(sources[key], 1) if s))
                    for key in ids
                },
            )
        return
    with (
        (HERE / "intents.tsv").open(encoding="utf-8") as src,
        path.open("w", encoding="utf-8") as out,
    ):
        for i, row in enumerate(csv.DictReader(src, delimiter="\t")):
            relevant = set()
            for j, field in enumerate(("support_a", "support_b", "near_miss")):
                # Opaque IDs avoid consistently putting positives first in ties.
                key = hashlib.sha256(f"{i}-{j}".encode()).hexdigest()[:12]
                text = "Rep: What would you like to discuss?\nBuyer: " + row[field]
                out.write(
                    json.dumps({"id": key, "domain": "b2b", "transcript": text}) + "\n"
                )
                if j < 2:
                    relevant.add((key, 2))
            yield "keyword", row["keyword"], "b2b", relevant
            yield "question", row["question"], "b2b", relevant
    for query in (
        "earthquake insurance",
        "warehouse lease",
        "Does anyone require a translator?",
        "Who asked for a paper catalog?",
    ):
        yield "absent", query, "b2b", set()


def dense_search(query, encoder, rows, vectors):
    vector = encoder.encode([query.replace('"', "")])[0]
    scores = vectors @ vector
    hits = {}
    for i in np.argsort(-scores, kind="stable"):
        key, line, _ = rows[i]
        hits.setdefault(key, line)
        if len(hits) == 20:
            break
    return list(hits.items())


def fuse(lexical, dense):
    values = defaultdict(float)
    # Prefer exact lexical evidence when both lists select the same call.
    evidence = {}
    for ranking in (lexical, dense):
        for rank, (key, line) in enumerate(ranking, 1):
            values[key] += 1 / (60 + rank)
            evidence.setdefault(key, line)
    return [(k, evidence[k]) for k in sorted(values, key=lambda k: -values[k])][:5]


def quality(ranking, relevant):
    hits = [i for i, pair in enumerate(ranking[:5], 1) if pair in relevant]
    return dict(
        hit1=int(1 in hits),
        precision5=len(hits) / 5,
        recall5=len(hits) / len(relevant),
        mrr5=1 / hits[0] if hits else 0,
    )


def relaxed_search(db, query, domain):
    """Control: preserve phrase groups but allow any group on a line."""
    expression = expression_for(query).replace('" AND "', '" OR "')
    with closing(sqlite3.connect(db)) as conn:
        rows = conn.execute(
            """
            SELECT l.call_id, l.line
            FROM line_search
            JOIN lines l ON line_search.rowid=l.id
            JOIN calls c ON l.call_id=c.id
            WHERE line_search MATCH ? AND c.domain=?
            ORDER BY bm25(line_search), l.call_id, l.line
        """,
            (expression, domain),
        )
        result = {}
        for key, line in rows:
            result.setdefault(key, line)
            if len(result) == 5:
                break
        return list(result.items())


def summarize(records):
    result = {}
    for kind in ["positive"] + sorted({r["kind"] for r in records}):
        group = [
            r
            for r in records
            if (bool(r["gold"]) if kind == "positive" else r["kind"] == kind)
        ]
        block = {"n": len(group)}
        for mode in (*MODES, "bm25_or"):
            if group[0]["gold"]:
                scores = [quality(r[mode], r["gold"]) for r in group]
                block[mode] = {
                    k: round(mean(v[k] for v in scores), 4) for k in scores[0]
                }
            else:
                block[mode] = {"nonempty": sum(bool(r[mode]) for r in group)}
        result[kind] = block
    return result


async def measure(folder, suite, encoder, repeats):
    path = folder / f"{suite}.jsonl"
    cases = list(generate(path, suite))
    db = path.with_suffix(".sqlite")
    start = perf_counter()
    build(db, jsonl=path, synthetic=True)
    build_s = perf_counter() - start
    server = create_server(db, 8000)
    segments = defaultdict(list)
    with closing(sqlite3.connect(db)) as conn:
        for d, key, line, text in conn.execute(
            "SELECT c.domain,c.id,l.line,l.text FROM calls c JOIN lines l ON c.id=l.call_id ORDER BY c.id,l.line"
        ):
            segments[d].append((key, line, text))
    evidence = {
        (key, n): (d, text) for d, rows in segments.items() for key, n, text in rows
    }
    start = perf_counter()
    unique = list(dict.fromkeys(text for _, text in evidence.values()))
    encoded = np.vstack(
        [encoder.encode(unique[i : i + 32]) for i in range(0, len(unique), 32)]
    )
    lookup = dict(zip(unique, encoded))
    vectors = {
        d: np.stack([lookup[r[2]] for r in rows]) for d, rows in segments.items()
    }
    encode_s = perf_counter() - start
    del lookup, encoded
    timings = defaultdict(list)
    records = []
    for sweep in range(repeats):
        for kind, q, d, gold in cases:
            start = perf_counter()
            _, data = await server.call_tool(
                "search", dict(query=q, domain=d, limit=20)
            )
            lex = [(x["id"], x["line"]) for x in data["results"]]
            mid = perf_counter()
            dense = dense_search(q, encoder, segments[d], vectors[d])
            end = perf_counter()
            hybrid = fuse(lex, dense)
            stop = perf_counter()
            for m, t in zip(MODES, (mid - start, end - mid, stop - start)):
                timings[m].append(t * 1000)
            for pair, x in zip(lex, data["results"]):
                if evidence[pair] != (d, x["text"]):
                    raise ValueError("Citation mismatch")
            for ranking in (lex, dense, hybrid):
                if len({k for k, _ in ranking}) != len(ranking) or any(
                    evidence[p][0] != d for p in ranking
                ):
                    raise ValueError("Duplicate or out-of-segment result")
            if sweep == 0:
                records.append(
                    dict(
                        kind=kind,
                        query=q,
                        domain=d,
                        gold=sorted(gold),
                        bm25_or=relaxed_search(db, q, d),
                        bm25=lex[:5],
                        dense=dense[:5],
                        hybrid=hybrid,
                    )
                )
    if suite == "intent":
        with (folder / "evidence.jsonl").open("w", encoding="utf-8") as out:
            for key, n, text in segments["b2b"]:
                if n == 2:
                    print(
                        json.dumps(dict(id=key, line=n, text=text), ensure_ascii=False),
                        file=out,
                    )
    return dict(
        metrics=summarize(records),
        lines=len(evidence),
        unique_lines=len(unique),
        index_s=round(build_s, 4),
        dense_build_s=round(encode_s, 4),
        sqlite_bytes=db.stat().st_size,
        vector_bytes=sum(v.nbytes for v in vectors.values()),
        latency_ms={
            m: {
                f"p{p}": round(sorted(ts)[math.ceil(len(ts) * p / 100) - 1], 3)
                for p in (50, 95, 99)
            }
            for m, ts in timings.items()
        },
    ), records


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("Use at least one sweep")
    prepare(args.model_dir, args.download)
    args.out.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    encoder = Encoder(args.model_dir)
    report = dict(
        model_revision=REV,
        load_s=round(perf_counter() - start, 4),
        python=platform.python_version(),
        machine=platform.machine(),
        system=platform.system(),
        sqlite=sqlite3.sqlite_version,
        numpy=np.__version__,
        onnxruntime=ort.__version__,
        repeats=args.repeats,
    )
    with tempfile.TemporaryDirectory() as tmp:
        for suite in ("scale", "intent"):
            report[suite], records = await measure(
                Path(tmp), suite, encoder, args.repeats
            )
            with (args.out / f"{suite}.jsonl").open("w", encoding="utf-8") as out:
                for record in records:
                    print(json.dumps(record), file=out)
        (args.out / "evidence.jsonl").write_bytes(
            (Path(tmp) / "evidence.jsonl").read_bytes()
        )
    (args.out / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    asyncio.run(main())
