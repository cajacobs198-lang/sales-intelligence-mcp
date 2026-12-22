"""Exercise read consistency during a local index swap."""
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3

from benchmark import scores
from index import build


class RegressionTests(unittest.TestCase):
    def test_scoring(self):
        self.assertEqual(scores(["a", "b"], {"b", "c"}), (.2, .5, .5))
        self.assertEqual(scores([], {"b"}), (0, 0, 0))

    def test_open_readers_keep_old_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.db"
            source = path.with_suffix(".jsonl")
            source.write_text(json.dumps(dict(id="new", domain="b2b", transcript="Hello")))
            build(path, demo=True)
            sql = "SELECT count(*) FROM calls"
            with closing(sqlite3.connect(path)) as reader:
                self.assertEqual(reader.execute(sql).fetchone(), (6,))
                with ThreadPoolExecutor(max_workers=1) as pool:
                    pool.submit(build, path, jsonl=source).result(timeout=10)
                with closing(sqlite3.connect(path)) as fresh:
                    self.assertEqual(fresh.execute(sql).fetchone(), (1,))
                self.assertEqual(reader.execute(sql).fetchone(), (6,))

    def test_refuse_to_replace_unrelated_sqlite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "other.db"
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE unrelated (id INTEGER)")
            before = path.read_bytes()
            with self.assertRaisesRegex(ValueError, "unrelated"):
                build(path, demo=True)
            self.assertEqual(path.read_bytes(), before)
