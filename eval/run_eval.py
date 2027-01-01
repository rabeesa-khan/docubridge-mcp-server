"""Evaluation runner for DocuBridge MCP retrieval.

Reports Recall@1/3/5, MRR, no-answer accuracy, snippet quality, latency,
and a breakdown per document. Exits with code 1 when quality gates fail.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

from server.text import raw_words
from server.tools.search_docs import search_documents

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASETS = {
    "dev": PROJECT_ROOT / "eval" / "questions.json",
    "heldout": PROJECT_ROOT / "eval" / "heldout_questions.json",
}

DEFAULT_GATES = {
    "recall_at_3": 0.90,
    "mrr": 0.80,
    "no_answer_accuracy": 1.0,
}


def snippet_is_clean(snippet: str, query: str) -> bool:
    """Return True when a snippet is short, plain, and relevant to the query."""
    if not isinstance(snippet, str) or not snippet.strip():
        return False
    if len(snippet) > 303 or "\n" in snippet or "```" in snippet or "|" in snippet:
        return False
    if snippet.lstrip().startswith("#"):
        return False
    words = [word for word in raw_words(query) if len(word) >= 3]
    if words and not any(word in snippet.lower() for word in words):
        return False
    return True


def evaluate_dataset(name: str, path: Path) -> dict:
    """Run all questions of one dataset and return metrics."""
    with open(path, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    questions = dataset["questions"]

    # Warm up the index cache before timing.
    search_documents("warm up query")

    answerable = 0
    recall_1 = 0
    recall_3 = 0
    recall_5 = 0
    reciprocal_rank_sum = 0.0
    no_answer_total = 0
    no_answer_correct = 0
    latency_ms: list[float] = []
    snippet_total = 0
    snippet_clean = 0
    per_document: dict[str, dict[str, int]] = {}
    failures: list[str] = []

    print(f"\n========== Dataset: {name} ==========")

    for item in questions:
        query = item["question"]
        expected_docs = item["expected_docs"]

        started = time.perf_counter()
        results = search_documents(query, limit=5)
        latency_ms.append((time.perf_counter() - started) * 1000)

        retrieved_paths = [result["path"] for result in results]

        if not expected_docs:
            no_answer_total += 1
            passed = len(results) == 0
            if passed:
                no_answer_correct += 1
            else:
                failures.append(f"{item['id']}: expected no results, got {retrieved_paths}")
            status = "PASS" if passed else "FAIL"
            print(f"[{status}] {item['id']}: {query}")
            print(f"       Expected: no results")
            print(f"       Retrieved: {retrieved_paths}\n")
            continue

        answerable += 1

        relevant_rank = None
        for rank, doc_path in enumerate(retrieved_paths, start=1):
            if doc_path in expected_docs:
                relevant_rank = rank
                break

        if relevant_rank is not None and relevant_rank <= 1:
            recall_1 += 1
        if relevant_rank is not None and relevant_rank <= 3:
            recall_3 += 1
        if relevant_rank is not None and relevant_rank <= 5:
            recall_5 += 1
        if relevant_rank is not None:
            reciprocal_rank_sum += 1 / relevant_rank

        expected_doc = expected_docs[0]
        bucket = per_document.setdefault(expected_doc, {"questions": 0, "top1": 0, "in_top5": 0})
        bucket["questions"] += 1
        if relevant_rank == 1:
            bucket["top1"] += 1
        if relevant_rank is not None:
            bucket["in_top5"] += 1

        if results:
            snippet_total += 1
            if snippet_is_clean(results[0]["snippet"], query):
                snippet_clean += 1

        passed = relevant_rank is not None and relevant_rank <= 3
        status = "PASS" if passed else "FAIL"
        if not passed:
            failures.append(f"{item['id']}: expected {expected_docs}, got {retrieved_paths}")

        print(f"[{status}] {item['id']}: {query}")
        print(f"       Expected: {expected_docs}")
        print(f"       Retrieved: {retrieved_paths}")
        print(f"       Relevant document rank: {relevant_rank}\n")

    if answerable:
        metrics = {
            "questions": len(questions),
            "answerable": answerable,
            "no_answer": no_answer_total,
            "recall_at_1": recall_1 / answerable,
            "recall_at_3": recall_3 / answerable,
            "recall_at_5": recall_5 / answerable,
            "mrr": reciprocal_rank_sum / answerable,
        }
    else:
        metrics = {
            "questions": len(questions),
            "answerable": 0,
            "no_answer": no_answer_total,
            "recall_at_1": 0.0,
            "recall_at_3": 0.0,
            "recall_at_5": 0.0,
            "mrr": 0.0,
        }

    metrics["no_answer_accuracy"] = (
        no_answer_correct / no_answer_total if no_answer_total else 1.0
    )
    metrics["snippet_clean_rate"] = (
        snippet_clean / snippet_total if snippet_total else 1.0
    )
    metrics["avg_latency_ms"] = statistics.mean(latency_ms) if latency_ms else 0.0
    metrics["p50_latency_ms"] = statistics.median(latency_ms) if latency_ms else 0.0
    metrics["per_document"] = per_document
    metrics["failures"] = failures

    print("============== Summary ==============")
    print(f"Questions: {len(questions)} (answerable: {answerable}, no-answer: {no_answer_total})")
    print(f"Recall@1: {metrics['recall_at_1']:.2%}")
    print(f"Recall@3: {metrics['recall_at_3']:.2%}")
    print(f"Recall@5: {metrics['recall_at_5']:.2%}")
    print(f"MRR: {metrics['mrr']:.4f}")
    print(f"No-answer accuracy: {metrics['no_answer_accuracy']:.2%}")
    print(f"Snippet clean rate: {metrics['snippet_clean_rate']:.2%}")
    print(f"Latency: avg {metrics['avg_latency_ms']:.2f} ms, p50 {metrics['p50_latency_ms']:.2f} ms")
    print("Per document (top-1 / questions):")
    for doc_path in sorted(per_document):
        bucket = per_document[doc_path]
        print(f"  {doc_path}: {bucket['top1']}/{bucket['questions']}")
    if failures:
        print("Failures:")
        for failure in failures:
            print(f"  - {failure}")
    print("=====================================\n")

    return metrics


def run_evaluation(dataset_names: list[str], gates: dict[str, float]) -> int:
    """Run the requested datasets and return an exit code."""
    summaries = {}
    for name in dataset_names:
        summaries[name] = evaluate_dataset(name, DATASETS[name])

    heldout = summaries.get("heldout")
    if heldout is None:
        return 0

    gate_failures = []
    if heldout["recall_at_3"] < gates["recall_at_3"]:
        gate_failures.append(
            f"Recall@3 {heldout['recall_at_3']:.2%} < {gates['recall_at_3']:.2%}"
        )
    if heldout["mrr"] < gates["mrr"]:
        gate_failures.append(f"MRR {heldout['mrr']:.4f} < {gates['mrr']:.4f}")
    if heldout["no_answer_accuracy"] < gates["no_answer_accuracy"]:
        gate_failures.append(
            f"No-answer accuracy {heldout['no_answer_accuracy']:.2%} < {gates['no_answer_accuracy']:.2%}"
        )

    if gate_failures:
        print("QUALITY GATES: FAIL")
        for failure in gate_failures:
            print(f"  - {failure}")
        return 1

    print("QUALITY GATES: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run DocuBridge retrieval evaluation.")
    parser.add_argument(
        "--dataset",
        choices=["dev", "heldout", "all"],
        default="all",
        help="Which dataset to run (default: all).",
    )
    parser.add_argument("--min-recall-at-3", type=float, default=DEFAULT_GATES["recall_at_3"])
    parser.add_argument("--min-mrr", type=float, default=DEFAULT_GATES["mrr"])
    parser.add_argument("--min-no-answer", type=float, default=DEFAULT_GATES["no_answer_accuracy"])
    args = parser.parse_args()

    names = ["dev", "heldout"] if args.dataset == "all" else [args.dataset]
    gates = {
        "recall_at_3": args.min_recall_at_3,
        "mrr": args.min_mrr,
        "no_answer_accuracy": args.min_no_answer,
    }
    return run_evaluation(names, gates)


if __name__ == "__main__":
    sys.exit(main())
