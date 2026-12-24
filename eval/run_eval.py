
import json
from pathlib import Path

from server.tools.search_docs import search_documents


PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = PROJECT_ROOT / "eval" / "questions.json"


def run_evaluation():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    questions = dataset["questions"]

    recall_at_1 = 0
    recall_at_3 = 0
    recall_at_5 = 0
    reciprocal_rank_sum = 0.0

    print("\n========== DocuBridge MCP Evaluation ==========\n")

    for item in questions:
        query = item["question"]
        expected_docs = item["expected_docs"]

        results = search_documents(query, limit=5)

        retrieved_paths = [
            result["path"] for result in results
        ]

        # Find the rank of the first expected document.
        relevant_rank = None

        for rank, path in enumerate(retrieved_paths, start=1):
            if path in expected_docs:
                relevant_rank = rank
                break

        if relevant_rank is not None and relevant_rank <= 1:
            recall_at_1 += 1

        if relevant_rank is not None and relevant_rank <= 3:
            recall_at_3 += 1

        if relevant_rank is not None and relevant_rank <= 5:
            recall_at_5 += 1

        # Mean Reciprocal Rank calculation.
        if relevant_rank is not None:
            reciprocal_rank_sum += 1 / relevant_rank

        status = "PASS" if relevant_rank is not None else "FAIL"

        print(f"[{status}] Q{item['id']}: {query}")
        print(f"       Expected: {expected_docs}")
        print(f"       Retrieved: {retrieved_paths}")
        print(f"       Relevant document rank: {relevant_rank}\n")

    total = len(questions)

    if total > 0:
        r1 = (recall_at_1 / total) * 100
        r3 = (recall_at_3 / total) * 100
        r5 = (recall_at_5 / total) * 100
        mrr = reciprocal_rank_sum / total
    else:
        r1 = r3 = r5 = mrr = 0.0

    print("============== Evaluation Summary ==============")
    print(f"Total questions: {total}")
    print(f"Recall@1: {r1:.2f}%")
    print(f"Recall@3: {r3:.2f}%")
    print(f"Recall@5: {r5:.2f}%")
    print(f"Mean Reciprocal Rank (MRR): {mrr:.4f}")
    print("================================================\n")


if __name__ == "__main__":
    run_evaluation()
