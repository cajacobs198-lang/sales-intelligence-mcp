# What does a good search result look like?

A rep searching for “annual pricing” should be able to open the exact line and check who said it. A rep searching for “yearly fee” might mean the same thing. The current lexical index handles the first request better than the second.

Run `python evaluate.py` for 13 hand-labeled demo cases. Run `python benchmark.py --repeats 5` to regenerate the [measured sample](benchmark.json) in a temporary directory. Both run offline. The benchmark calls the MCP tool in process and excludes transport, LLM generation and indexing from search time.

| Synthetic workload | Cases per sweep | Observed behavior |
| --- | ---: | --- |
| Sector plus an exact phrase | 120 | Five relevant hits each |
| “Yearly fee” instead of “annual pricing” | 24 | All 24 missed |
| Correct phrase in the wrong segment | 24 | Zero false positives |

Each of 24 sectors has five topics with 20 calls each. Five calls use the exact phrase, one uses a paraphrase and 14 put the sector and topic on different lines. We label the six same-line calls relevant. A negative control searches the opposite segment. Some transcripts start with a blank line to exercise citation offsets.

Across the 144 positive queries, mean precision@5 and mean reciprocal rank@5 were both 0.8333. Mean recall@5 was 0.6944. With six relevant calls per query, even a perfect top five can recall only 5/6. Empty rankings score zero. Repeats measure timing and repeat the citation checks without multiplying the number of distinct labels.

Five sequential sweeps produced 840 searches. All 3,000 returned excerpts matched the source call, line and text. Nearest-rank p50, p95 and p99 were 0.742, 2.287 and 4.024 ms on one Linux x86-64 run. The 2,400-call index occupied 806,912 bytes. These short templated calls test mechanics. Real transcripts have longer turns, ambiguous speakers and different term distributions. Measure on your own corpus before sizing a deployment.

The benchmark fails on lost literal hits, duplicate results, segment leakage and invalid citations. It reports synonym performance separately so a future retrieval method can improve it without breaking the suite.
