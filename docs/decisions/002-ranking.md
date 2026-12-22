# BM25 for first-pass retrieval

Literal product names and quoted commitments are easy to inspect with FTS5. Embedding retrieval adds model distribution, versioning and indexing costs but may recover paraphrases. The [benchmark](../evaluation.md) shows a concrete miss. The initial benchmark measured only the lexical baseline.

## Follow-up experiment

The [MiniLM and hybrid comparison](../../experiments/README.md) tests the tradeoff on two fictional corpora. Hybrid improved first-result accuracy on buyer intent, but it returned candidates for every no-answer control. Keep BM25 as the default for verifiable literal lookup while evaluating abstention on independent data.
