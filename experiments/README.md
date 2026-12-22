# Which search finds a line that supports the answer?

**Hybrid search ranked supporting evidence first for 34 of 40 buyer queries.** Embeddings scored 28 and the existing BM25 tool scored 19. When no answer existed, both semantic methods still returned candidates on all 28 controls. Keep exact lookup available and treat semantic hits as leads to check against the transcript.

This is an offline comparison using fictional calls. The shipped server still uses SQLite FTS5. No customer records or external inference service are involved.

## Buyer intent

[Browse all 40 queries and compare the first retrieved statements side by side](results/examples.md)

Each of [20 scenarios](intents.tsv) has two supporting statements and a topically similar counterexample. Both a short keyword request and a natural question target the same supporting lines. All 60 calls compete on every query. A hit needs the correct call **and** line.

| Method | Keywords | Questions | First correct | Recall@5 | Precision@5 | MRR@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MCP BM25 | 19/20 | 0/20 | 47.5% | 25.0% | 10.0% | 0.488 |
| MiniLM embeddings | 13/20 | 15/20 | 70.0% | 92.5% | 37.0% | 0.846 |
| Hybrid | 19/20 | 15/20 | **85.0%** | **92.5%** | **37.0%** | **0.921** |
| BM25 with OR, diagnostic | 19/20 | 8/20 | 67.5% | 43.8% | 17.5% | 0.734 |

The existing MCP tool requires every query group on one line. It returned nothing for all 20 full questions. The OR control relaxes that requirement while retaining phrase groups. This explains part of the gap. Hybrid falls back to the dense ranking when there are no lexical matches, so it tied embeddings on questions. On keywords, fusion fixed seven dense errors and introduced one.

- **Where fusion helped.** For “cancel subscription”, MiniLM ranked “Do not cancel the subscription. We just need a new billing contact.” first. Hybrid put “Please cancel our subscription today.” first.
- **Where it hurt.** For “renew contract”, MiniLM correctly selected “We plan to renew the contract next month.” Fusion promoted “We have decided against renewing the contract.”
- **Where both failed.** For “Whose shipment is arriving late?”, both semantic methods preferred a buyer who feared a delay but received everything on time.

The keyword labels capture the intended business question even when the short phrase alone is ambiguous. There are only two relevant lines, so precision@5 tops out at 40%. Unfilled slots count as misses. MRR@5 averages the reciprocal of the first relevant rank, scoring zero if absent. These are 20 paired scenarios with authored labels and no independent human judgments. Small differences should be retested on held-out calls.

## Existing 2,400-call workload

| Test | MCP BM25 | MiniLM | Hybrid |
| --- | ---: | ---: | ---: |
| Exact phrases, correct first | 120/120 | 120/120 | 120/120 |
| “Yearly fee” paraphrases, correct first | 0/24 | 24/24 | 24/24 |
| Recall@5 across 144 positives | 69.4% | 83.3% | 83.3% |
| Wrong segment controls returning anything | 0/24 | 24/24 | 24/24 |
| Unrelated queries on buyer suite returning anything | 0/4 | 4/4 | 4/4 |

The [existing generator](../benchmark.py) has six relevant calls per positive query and five result slots. The 24 paraphrases repeat one wording across sectors. The 4,800 indexed lines contain only 340 distinct texts. This fixture favors repeated exact text and tests mechanics. In particular the OR control can match the sector alone and break ties by ID, which encodes topic order. Use the buyer suite to assess the OR control.

**No-answer behavior matters.** Every method respected the requested segment. The wrong-segment controls test whether search abstains when all valid answers lie outside that segment. Exact cosine search always returns nearest neighbors here, and hybrid inherits them. The OR control also returned results on 27 of 28 controls. These are nonempty rankings, not generated answers. Before deploying a semantic option, calibrate an abstention rule on separate labeled data and measure its cost in missed answers. For literal quotes, keep the current lexical tool.

## Cost on the 2,400-call suite

| Path | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| MCP BM25 | 1.36 ms | 2.82 ms | 4.37 ms |
| MiniLM and exhaustive cosine | 6.06 ms | 14.98 ms | 16.04 ms |
| Sequential hybrid | 7.49 ms | 16.46 ms | 17.68 ms |

Three CPU sweeps on Linux x86-64, 504 timings per path on this suite. These are nearest-rank percentiles. The lexical path includes in-process MCP dispatch and opening SQLite. The dense path includes uncached query encoding and in-memory search. Hybrid measures both sequentially plus fusion. Neither path measures network, generation or user interface time. The OR control is a ranking diagnostic only.

SQLite built in 0.039 s and used 806,912 bytes on disk. Model and tokenizer initialization took 0.317 s after download and verification. Encoding distinct texts and expanding to one float32 vector per line added 1.923 s and 7,372,800 bytes of vector payload. This excludes model weights and runtime memory. Repetition makes encoding cheaper than on typical transcripts.

## Implementation

1. **BM25** calls the [unmodified MCP tool](../server.py) with the same query and segment, at depth 20. SQLite uses the Porter tokenizer and the highest-ranking line per call.
2. **Dense** uses [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) via ONNX Runtime on one CPU thread. The encoder strips query quotation delimiters, caps input at 256 tokens, pools nonpadding tokens and normalizes to unit length. It scores every eligible line by cosine similarity and keeps the best line per call. Stable ties follow call ID and line order.
3. **Hybrid** sums 1/(60 + one-based rank) per call across the top 20 from each path. Ties follow first observation, lexical first. Overlapping calls show the lexical line. No threshold or learned weights are fitted.

Rankings use the first sweep. Further sweeps measure timing. [Raw metrics](results/summary.json) include both workloads. Inspect [intent rankings](results/intent.jsonl) alongside the [buyer lines](results/evidence.jsonl), or inspect [scale rankings](results/scale.jsonl). Each pair is a call ID and one-based line number.

## Reproduce from the repository root

Use Python 3.12 in a fresh environment. Model files are optional, pinned by revision and checked against SHA-256 digests before loading.

```sh
python -m pip install -r experiments/requirements.txt
python -m unittest experiments.test_compare -v
python -m experiments.compare --download --model-dir experiments/model --out /tmp/sales-comparison
```

Omit `--download` to repeat offline with the cached files. Leave the output directory separate from the checked-in results. The offline tests rebuild aggregate scores from the saved rankings and validate labels, segment membership and line positions. They do not download or execute the model. Timing varies by hardware and runtime.
