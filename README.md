# Sales Intelligence MCP

**Did the buyer object to the price?** Two calls in the [fictional demo](demo/calls.jsonl) mention “our pricing.” The next line changes what the rep should do.

| Account | Buyer’s words | Follow-up |
| --- | --- | --- |
| Harbor Loom · `demo-b2b-001`, line 2 | “That fits our budget if the scanners work offline.” | Test the scanners offline with the warehouse supervisor. |
| Demo household A · `demo-b2c-001`, line 2 | “The annual option is too expensive for me.” | Offer the smaller monthly plan. |

The server returns one ranked match per call. A rep can open the surrounding transcript with stable line numbers, compare mention rates across segments and check a saved account brief against the source.

## Why I built it

My first sales-call search tool ran in Slack and saw little use. The team already worked in Claude, so I moved search there through MCP. [The rollout](https://github.com/cajacobs198-lang/cajacobs198-lang/blob/main/cases/calls-wiki.md) covered roughly 1,000 calls and an audience of about 25 reps and executives. This public rebuild runs locally on six fictional calls and includes setup instructions for Codex.

![Search for our pricing and open the buyer’s reply in the original call.](docs/demo.gif)

## How well does it find the right line?

In an [offline comparison of BM25, embeddings and hybrid search](experiments/README.md), hybrid search put supporting evidence first for 34 of 40 buyer queries. The shipped SQLite FTS5 search did so for 19. The hybrid method also returned candidates for all 28 queries with no supporting answer. The experiment includes the test cases, individual citations and a reproducible CPU benchmark.

## Try the packaged demo

With an activated Python 3.11+ environment, run these commands from the checkout in a fresh directory without an existing `sales.sqlite3`.

```sh
python -m pip install .
sales-index --demo
codex mcp add sales-intelligence -- "$(command -v sales-mcp)" --db "$PWD/sales.sqlite3"
```

For an isolated container, build with `docker build -t sales-demo .` and connect your stdio client to `docker run --rm -i --network none sales-demo`. The image contains the six fictional calls. Keep custom transcripts outside the build context.

[Architecture and tradeoffs](docs/architecture.md) · [Benchmark methodology and results](docs/evaluation.md) · [Changelog](CHANGELOG.md)

## Start with the original demo

Use Python 3.11+ with SQLite 3.35+ and FTS5. The stdio integration workflow targets Linux and macOS.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python index.py --demo
codex mcp add sales-intelligence -- "$PWD/.venv/bin/python" -B "$PWD/server.py"
codex mcp get sales-intelligence
```

The demo contains six fictional calls and works offline after dependency installation. If `codex` is missing from your shell, use the full path to your installed CLI. Start a fresh Codex chat after registration.

> Use the `sales-intelligence` MCP tool to search B2B transcripts for “our pricing”. Open the result and cite the call ID and line.

The expected first match is `demo-b2b-001`, line 1. For a second demo, compare pricing mentions by segment and inspect the context of the buyer objection in `demo-b2c-001`. The three-call segments illustrate how counts work.

| Tool | Result |
| --- | --- |
| `corpus_overview` | Database provenance, date coverage, segment counts, and available topics |
| `search` | Ranked evidence with call IDs, line numbers, and original source filenames |
| `fetch` | Paginated transcript lines by call ID |
| `sales_signals` | Distinct-call keyword counts, denominators, and ranked examples |
| `wiki_search` | Ranked Markdown excerpts by wiki-relative page path |
| `wiki_fetch` | Numbered Markdown lines, including source links and cross-references |

Search matches stemmed terms on the same transcript line. Quotes keep terms in phrase order. Topic rates measure keyword mentions. A mention can come from either speaker, and the context is needed to establish buyer intent, an objection, a commitment, or an outcome.

## Build SQLite from transcripts

For your own data, create a UTF-8 JSON Lines file with one call per row. Each record needs a unique `id`, a `domain` of `b2b` or `b2c`, and a `transcript` string. Optional fields are `call_date` (`YYYY-MM-DD`), `account`, and `opportunity`. Use JSON newline escapes inside the transcript. Evidence line numbers start at 1 and include blank lines in the numbering.

```json
{"id":"call-001","domain":"b2b","call_date":"2025-01-08","transcript":"Rep: Our pricing starts at $300.\nBuyer: What does that include?"}
```

```sh
.venv/bin/python index.py --jsonl calls.jsonl --db my-sales.sqlite3
.venv/bin/python -B server.py --db my-sales.sqlite3
```

The second command starts a stdio MCP server. To use a custom database in Codex, add `--db /absolute/path/to/my-sales.sqlite3` after the server script in the registration command. Add `--synthetic` when importing fictional JSONL.

An optional import downloads the pinned SalesTranscriptQA archives. Use `--archive-dir /path/to/archives` to read both pinned ZIPs from disk instead.

```sh
.venv/bin/python index.py --sales-transcript-qa --db archive.sqlite3
```

The importer validates source records, verifies the two archive checksums, builds and checks the FTS index in a temporary database, and replaces the target only after success. Each database contains its schema version and corpus provenance. A database from the earlier prototype needs to be rebuilt with this importer. Searches open SQLite read-only, and queries have a 1.5-second SQLite execution budget.

On one local full-archive run with eight results, the MCP endpoint returned a pricing phrase in 25 ms and the broad term `the` in 360 ms. These are single-run measurements, including MCP handling. The SQL budget limits work when a query is unusually broad.

## Store a wiki alongside transcripts

The same database can hold durable Markdown summaries, account notes, and topic pages. Search the wiki for prior synthesis, then open the cited transcript lines when you need to verify a claim. The demo includes two linked wiki pages. Add a transcript citation with `[label](transcript:CALL_ID#L2-L5)` and use relative Markdown links to cross-reference pages.

```sh
.venv/bin/python index.py --jsonl calls.jsonl --wiki-dir ./wiki --db my-sales.sqlite3
```

Add `--wiki-dir` to any transcript import mode. `--demo` automatically imports the bundled pages unless you supply a different directory. The importer stores each Markdown page, its wiki-relative path and source hash, and a separate full-text index over its lines. Wiki search matches stemmed terms on the same line. It leaves transcript search and mention counts independent of what the wiki says.

> Use `wiki_search` to find “consumer buyer”. Open the matching page with `wiki_fetch`, then verify its affordability claim against the cited transcript using `fetch`.

Keep the Markdown files in Git so page edits can be reviewed. A person or an agent can write and revise them outside the server. Rebuild SQLite after edits or deletions to refresh the snapshot. This server does not generate or update summaries automatically. An older versioned transcript-only database can still answer transcript queries. Rebuild it with the new importer to enable wiki tools.

## Check retrieval and citations offline

Run `.venv/bin/python evaluate.py` after installing the requirements. The [evaluation script](evaluate.py) builds a temporary index and calls the same search tool a client uses. It leaves any existing index untouched.

| Check on six fictional calls | Result |
| --- | ---: |
| Expected call and line ranked first | 9 of 9 |
| Negative queries returning any result | 0 of 4 |
| Returned excerpts matching the cited source line | 9 of 9 |

The negative cases check a domain exclusion, reversed phrase, words on different lines and an absent term. These hand-labeled examples catch regressions in exact retrieval and citations. They do not estimate accuracy on new sales conversations. The [stdio integration test](tests/test_mcp.py) separately exercises the client transport.

## Test and transports

```sh
.venv/bin/python -m unittest discover -s tests -v
```

GitHub Actions runs the tests on Linux and macOS using the original demo. The integration test builds SQLite, starts the MCP server as a subprocess, initializes the protocol, discovers the tools, verifies search and transcript evidence, checks topic counts, follows a wiki citation to transcript evidence, and closes the server. The tests also verify that a failed import preserves the previous database and an unrelated database is rejected.

Stdio is the desktop path. On POSIX, the server uses event-loop pipes because the SDK's thread-backed stdio stalled in the development desktop sandbox. MCP session handling and tool dispatch use public SDK interfaces. Optional Streamable HTTP runs on loopback for local testing.

```sh
.venv/bin/python -B server.py --transport streamable-http
```

The endpoint is `http://127.0.0.1:8765/mcp`. It has no application authentication. Keep it local. Transcript text and metadata are untrusted evidence, and the server exposes no write tools.

## Licenses

The project code and the original six-call demo use the [MIT License](LICENSE). The optional [SalesTranscriptQA](https://huggingface.co/datasets/EndgameLabs/SalesTranscriptQA) corpus from Endgame Labs derives from [Salesforce AI Research CRMArena-Pro](https://huggingface.co/datasets/Salesforce/CRMArenaPro) and uses [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The repository contains the importer and upstream notices. It does not contain the upstream transcripts or a generated database. See [data notices](DATA_NOTICE.md).
