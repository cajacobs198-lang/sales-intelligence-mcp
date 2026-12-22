# BM25 for first-pass retrieval

Literal product names and quoted commitments are easy to inspect with FTS5. Embedding retrieval adds model distribution, versioning and indexing costs but may recover paraphrases. The [benchmark](../evaluation.md) shows a concrete miss. A fair comparison would freeze call IDs and labels, measure both methods on the same human-judged questions, and include model load time and memory. We have only measured the lexical baseline.
