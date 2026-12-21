"""Evaluate retrieval (dense vs BM25 vs hybrid) and optionally the full agent.

Usage:
    python -m eval.run_eval                 # retrieval metrics
    python -m eval.run_eval --e2e           # also run the agent (best with a real LLM key)
    EMBEDDING_BACKEND=tfidf python -m eval.run_eval   # offline baseline
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.config import get_settings
from app.service import build_retriever, build_service

DATASET = Path(__file__).parent / "dataset.json"
K = 3


def retrieval_metrics(retriever, items, mode: str) -> dict:
    hit1 = hitk = mrr = 0.0
    for item in items:
        hits = retriever.search(item["q"], k=K, mode=mode)
        ranks = [i for i, h in enumerate(hits, 1) if item["evidence"].lower() in h.chunk.text.lower()]
        if ranks:
            hit1 += ranks[0] == 1
            hitk += 1
            mrr += 1 / ranks[0]
    n = len(items)
    return {"hit@1": hit1 / n, f"hit@{K}": hitk / n, "mrr": mrr / n}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--e2e", action="store_true", help="also evaluate the full agent")
    args = parser.parse_args()

    data = json.loads(DATASET.read_text())
    settings = get_settings()
    retriever = build_retriever(settings)

    lines = [
        "# Evaluation results\n",
        f"- Embedding backend: `{settings.embedding_backend}`",
        f"- Chunks indexed: {len(retriever.chunks)}",
        f"- Answerable questions: {len(data['answerable'])}\n",
        "## Retrieval\n",
        f"| Mode | hit@1 | hit@{K} | MRR |",
        "|---|---|---|---|",
    ]
    for mode in retriever.MODES:
        m = retrieval_metrics(retriever, data["answerable"], mode)
        lines.append(f"| {mode} | {m['hit@1']:.2f} | {m[f'hit@{K}']:.2f} | {m['mrr']:.2f} |")

    if args.e2e:
        service = build_service(settings)
        answered = 0
        for item in data["answerable"]:
            result = service.ask(item["q"])
            answered += result["grounded"] and any(
                item["evidence"].lower() in s["snippet"].lower() or item["evidence"].lower() in result["answer"].lower()
                for s in result["sources"]
            )
        refused = sum(not service.ask(q)["grounded"] for q in data["unanswerable"])
        lines += [
            f"\n## End-to-end agent (`{settings.llm_provider}`)\n",
            f"- Answerable questions answered from the right evidence: {answered}/{len(data['answerable'])}",
            f"- Out-of-scope questions correctly refused: {refused}/{len(data['unanswerable'])}",
        ]

    report = "\n".join(lines)
    print(report)
    (Path(__file__).parent / "results.md").write_text(report + "\n")


if __name__ == "__main__":
    main()
