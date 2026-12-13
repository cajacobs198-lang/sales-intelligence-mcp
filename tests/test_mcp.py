"""Black-box MCP integration against a fresh demo database."""
import json
import queue
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = [sys.executable, "-B"]
TOOL_NAMES = {"corpus_overview", "search", "fetch", "sales_signals", "wiki_search", "wiki_fetch"}


class MCPIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        workspace = tempfile.TemporaryDirectory()
        cls.addClassCleanup(workspace.cleanup)
        cls.database = Path(workspace.name) / "demo.sqlite3"
        subprocess.run(
            [*PYTHON, str(ROOT / "index.py"), "--demo", "--db", str(cls.database)],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30,
        )

    def test_mcp_stdio(self):
        with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as stderr:
            with subprocess.Popen(
                [*PYTHON, str(ROOT / "server.py"), "--db", str(self.database)],
                cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
                text=True, encoding="utf-8",
            ) as process:
                def stop():
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=5)

                responses = queue.Queue()

                def read():
                    for line in process.stdout:
                        responses.put(line)
                    responses.put(None)

                reader = threading.Thread(target=read, daemon=True)
                reader.start()

                def send(method, params, request_id=None):
                    request = {"jsonrpc": "2.0", "method": method, "params": params}
                    if request_id is not None:
                        request["id"] = request_id
                    process.stdin.write(json.dumps(request) + "\n")
                    process.stdin.flush()
                    if request_id is None:
                        return None
                    try:
                        raw = responses.get(timeout=15)
                    except queue.Empty:
                        self.fail(f"No MCP response for {method}")
                    self.assertIsNotNone(raw, f"MCP server exited during {method}")
                    response = json.loads(raw)
                    self.assertEqual(response["id"], request_id)
                    self.assertIn("result", response, response)
                    return response["result"]

                def tool(name, arguments, request_id):
                    result = send("tools/call", {"name": name, "arguments": arguments}, request_id)
                    self.assertFalse(result.get("isError"), result)
                    return result["structuredContent"]

                try:
                    initialized = send("initialize", {
                        "protocolVersion": "2025-06-18",
                        "clientInfo": {"name": "ci-integration-test", "version": "1"},
                        "capabilities": {},
                    }, 1)
                    self.assertEqual(initialized["serverInfo"]["name"], "Sales Intelligence")
                    send("notifications/initialized", {})
                    tools = send("tools/list", {}, 2)["tools"]
                    self.assertEqual({item["name"] for item in tools}, TOOL_NAMES)
                    self.assertTrue(all(item["annotations"]["readOnlyHint"] for item in tools))

                    overview = tool("corpus_overview", {}, 3)
                    self.assertEqual({row["domain"]: row["calls"] for row in overview["coverage"]},
                                     {"b2b": 3, "b2c": 3})
                    self.assertEqual(overview["corpus"]["name"], "Original portfolio demo")
                    self.assertTrue(overview["corpus"]["synthetic"])
                    self.assertEqual(overview["wiki_pages"], 2)

                    search = tool("search", {"query": '"our pricing"', "domain": "b2b"}, 4)
                    self.assertEqual([(row["id"], row["line"]) for row in search["results"]],
                                     [("demo-b2b-001", 1)])
                    call = tool("fetch", {"id": "demo-b2b-001", "line_count": 1}, 5)
                    self.assertEqual(call["lines"][0]["text"], search["results"][0]["text"])
                    self.assertEqual(call["next_line"], 2)

                    stats = tool("sales_signals", {"topic": "pricing"}, 6)
                    self.assertEqual([(row["domain"], row["matched_calls"], row["total_calls"])
                                      for row in stats["coverage"]], [("b2b", 1, 3), ("b2c", 2, 3)])
                    wiki = tool("wiki_search", {"query": '"consumer buyer"'}, 7)
                    self.assertEqual([row["path"] for row in wiki["results"]], ["pricing.md"])
                    page = tool("wiki_fetch", {"path": "pricing.md", "line_count": 2}, 8)
                    self.assertEqual(page["title"], "Pricing and affordability")
                    self.assertEqual(page["lines"][1], {"line": 2, "text": ""})
                    self.assertEqual(page["next_line"], 3)
                    more = tool("wiki_fetch", {"path": "pricing.md", "start_line": 3}, 9)
                    markdown = "\n".join(line["text"] for line in more["lines"])
                    self.assertIn("transcript:demo-b2c-001#L1-L4", markdown)
                    self.assertIn("(sales/procurement.md)", markdown)
                    evidence = tool("fetch", {"id": "demo-b2c-001", "start_line": 2, "line_count": 1}, 10)
                    self.assertIn("too expensive", evidence["lines"][0]["text"])
                    result = send("tools/call", {"name": "fetch", "arguments": {"id": "missing"}}, 11)
                    self.assertTrue(result["isError"])

                    process.stdin.close()
                    self.assertEqual(process.wait(timeout=10), 0)
                except Exception:
                    stop()
                    stderr.seek(0)
                    print(stderr.read(), file=sys.stderr)
                    raise
                finally:
                    stop()
                    reader.join(timeout=5)

    def test_invalid_import_preserves_existing_database(self):
        original = self.database.read_bytes()
        with tempfile.TemporaryDirectory() as temporary:
            malformed = Path(temporary) / "invalid.jsonl"
            malformed.write_text('{"id":"missing-transcript","domain":"b2b"}\n', encoding="utf-8")
            result = subprocess.run(
                [*PYTHON, str(ROOT / "index.py"), "--jsonl", str(malformed),
                 "--db", str(self.database)],
                capture_output=True, text=True, timeout=20,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid.jsonl:1", result.stderr)
        self.assertEqual(self.database.read_bytes(), original)

    def test_imports_custom_jsonl_with_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "custom.jsonl"
            path = Path(temporary) / "custom.sqlite3"
            source.write_text(json.dumps({
                "id": "call-1", "domain": "b2b", "transcript": "Rep: Hello\n\nBuyer: Hi",
            }) + "\n", encoding="utf-8")
            subprocess.run(
                [*PYTHON, str(ROOT / "index.py"), "--jsonl", str(source), "--synthetic",
                 "--db", str(path)], check=True, capture_output=True, text=True, timeout=20,
            )
            with closing(sqlite3.connect(path)) as db:
                metadata = json.loads(db.execute("SELECT document FROM provenance").fetchone()[0])
                self.assertEqual(metadata["name"], "custom.jsonl")
                self.assertTrue(metadata["synthetic"])
                self.assertEqual(db.execute("SELECT line FROM lines ORDER BY line").fetchall(),
                                 [(1,), (3,)])

    def test_rejects_unversioned_database(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "unrelated.sqlite3"
            sqlite3.connect(path).close()
            result = subprocess.run(
                [*PYTHON, str(ROOT / "server.py"), "--db", str(path)],
                capture_output=True, text=True, timeout=15,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unsupported database", result.stderr)


if __name__ == "__main__":
    unittest.main()
