# How a query reaches its source

```mermaid
flowchart LR
  A[JSONL or pinned archive] --> B[Validate and number lines]
  W[Markdown wiki] --> C[Staging database]
  B --> C
  C --> D[Build and verify FTS5 indexes]
  D --> E[Atomic file replacement]
  E --> F[(SQLite)]
  G[MCP client] --> H[Read-only tools]
  H --> F
  F --> I[Ranked excerpts with source IDs]
  I --> G
```

A database build writes beside the destination, checks both indexes, closes the staging connection, then replaces the file. An open POSIX reader finishes on its original snapshot. A new connection sees the replacement. A search and a later fetch can straddle a refresh, so compare provenance before quoting. Keep a copy of the source if citations must remain reproducible.

The server opens a query-only connection per tool call. Search tokenizes the query, requires matching terms on one line and scores candidate lines with BM25. A window function keeps the best line per call. Ties use the earliest line and then call ID. A search hit shows up to 1,400 characters. Fetch the transcript for context.

[Storage decision](decisions/001-storage.md) · [Ranking decision](decisions/002-ranking.md) · [Citations](decisions/003-citations.md) · [Evaluation and limits](evaluation.md)
