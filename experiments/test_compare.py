"""Offline checks for experiment logic and published rankings. No model download."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from .examples import render
from .compare import HERE, MODES, dense_search, fuse, generate, quality, summarize


class Comparison(unittest.TestCase):
    def test_score_requires_correct_line_and_penalizes_short_lists(self):
        result = quality([("a", 9), ("b", 2)], {("a", 1), ("b", 2)})
        self.assertEqual(result, dict(hit1=0, precision5=0.2, recall5=0.5, mrr5=0.5))
        self.assertEqual(quality([], {("b", 2)})["mrr5"], 0)

    def test_fusion_keeps_lexical_line_for_shared_calls(self):
        self.assertEqual(
            fuse([("a", 1), ("b", 2)], [("b", 3), ("c", 1)]),
            [("b", 2), ("a", 1), ("c", 1)],
        )
        self.assertEqual(fuse([], [("z", 5)]), [("z", 5)])

    def test_dense_keeps_best_line_per_call(self):
        class Fake:
            def encode(self, queries):
                return np.array([[1.0, 0.0]])

        rows = [("a", 1, "first"), ("a", 2, "best"), ("b", 1, "other")]
        self.assertEqual(
            dense_search(
                "test", Fake(), rows, np.array([[0.0, 1.0], [1.0, 0.0], [0.8, 0.6]])
            ),
            [("a", 2), ("b", 1)],
        )

    def test_examples_match_rankings(self):
        results = HERE / "results"
        self.assertEqual(
            render(results), (results / "examples.md").read_text(encoding="utf-8")
        )

    def test_rebuild_published_metrics_from_rankings(self):
        results = HERE / "results"
        report = json.loads((results / "summary.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            for suite in ("scale", "intent"):
                path = Path(folder) / "corpus.jsonl"
                cases = list(generate(path, suite))
                calls = {
                    row["id"]: row
                    for row in map(
                        json.loads, path.read_text(encoding="utf-8").splitlines()
                    )
                }
                records = list(
                    map(
                        json.loads,
                        (results / f"{suite}.jsonl").read_text().splitlines(),
                    )
                )
                for (kind, q, domain, truth), row in zip(cases, records, strict=True):
                    self.assertEqual(
                        (kind, q, domain), (row["kind"], row["query"], row["domain"])
                    )
                    self.assertEqual(truth, set(map(tuple, row["gold"])))
                    for method in (*MODES, "bm25_or"):
                        hits = row[method]
                        self.assertLessEqual(len(hits), 5)
                        self.assertEqual(len(hits), len({key for key, _ in hits}))
                        for key, line in hits:
                            self.assertEqual(calls[key]["domain"], domain)
                            self.assertGreater(line, 0)
                            self.assertTrue(
                                calls[key]["transcript"].splitlines()[line - 1].strip()
                            )
                self.assertEqual(summarize(records), report[suite]["metrics"])
