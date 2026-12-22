"""Render the saved buyer-intent rankings as a browsable comparison."""

import json
from pathlib import Path

RESULTS = Path(__file__).parent / "results"


def render(folder):
    def rows(name):
        return [
            json.loads(line)
            for line in (folder / name).read_text(encoding="utf-8").splitlines()
        ]

    lines = {
        (r["id"], r["line"]): r["text"].removeprefix("Buyer: ")
        for r in rows("evidence.jsonl")
    }
    output = [
        "# First results by buyer intent",
        "",
        "Each pair shares a target intent. **Hit** means the retrieved line supports that target. "
        "**Miss** includes plausible but contradictory statements. A dash means search returned nothing.",
        "",
        "[Summary and methodology](../README.md) · [Labels](../intents.tsv) · [Rankings](intent.jsonl)",
    ]
    for record in rows("intent.jsonl"):
        if record["kind"] == "keyword":
            output.extend(["", f"## {record['query'].capitalize()}", ""])
        elif record["kind"] == "absent":
            continue
        else:
            output.extend(["", f"**{record['query']}**", ""])
        output.extend(
            ["| Method | First result | Buyer statement |", "| --- | --- | --- |"]
        )
        for method, label in [
            ("bm25", "BM25"),
            ("dense", "MiniLM"),
            ("hybrid", "Hybrid"),
            ("bm25_or", "BM25 OR"),
        ]:
            ranking = record[method]
            if not ranking:
                output.append(f"| {label} | — | |")
                continue
            pair = ranking[0]
            status = "Hit" if pair in record["gold"] else "Miss"
            text = lines[tuple(pair)]
            output.append(f"| {label} | **{status}** | {text.replace('|', '&#124;')} |")
    return "\n".join(output) + "\n"


if __name__ == "__main__":
    (RESULTS / "examples.md").write_text(render(RESULTS), encoding="utf-8")
