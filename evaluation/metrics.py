"""Retrieval and LLM-judge evaluation metrics and summary CLI."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence


def recall_at_k(retrieved_ids: Sequence[Any], relevant_ids: Sequence[Any]) -> float:
    """Compute Recall@k = |Retrieved ∩ Relevant| / |Relevant|."""
    if not relevant_ids:
        return 0.0
    return len(set(retrieved_ids) & set(relevant_ids)) / len(set(relevant_ids))


def precision_at_k(retrieved_ids: Sequence[Any], relevant_ids: Sequence[Any]) -> float:
    """Compute Precision@k = |Retrieved ∩ Relevant| / |Retrieved|."""
    if not retrieved_ids:
        return 0.0
    return len(set(retrieved_ids) & set(relevant_ids)) / len(retrieved_ids)


def mrr(retrieved_ids: Sequence[Any], relevant_ids: Sequence[Any]) -> float:
    """Compute Mean Reciprocal Rank (single-query RR)."""
    relevant_set = set(relevant_ids)
    for idx, rid in enumerate(retrieved_ids, start=1):
        if rid in relevant_set:
            return 1.0 / idx
    return 0.0


def compute_mean_metrics(results: Iterable[Dict[str, Any]]) -> Dict[str, float]:
    """Aggregate mean retrieval and LLM-based metrics across evaluation records."""
    metrics_sum: Dict[str, float] = defaultdict(float)
    metrics_count: Dict[str, int] = defaultdict(int)

    for record in results:
        for key, value in record.get("retrieval", {}).items():
            metrics_sum[key] += float(value)
            metrics_count[key] += 1

        for key in ("context_relevance", "faithfulness", "correctness"):
            if key in record and record[key] is not None:
                metrics_sum[key] += float(record[key])
                metrics_count[key] += 1

    return {
        key: round(metrics_sum[key] / metrics_count[key], 4)
        for key in metrics_sum
        if metrics_count[key] > 0
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Tính điểm trung bình các chỉ số đánh giá từ file JSON kết quả."
    )
    parser.add_argument(
        "result_file",
        type=Path,
        help="Đường dẫn tới file JSON kết quả (ví dụ: result/rerank/comprehensive_1_drug.json)",
    )
    args = parser.parse_args()

    with args.result_file.open("r", encoding="utf-8") as f:
        results = json.load(f)

    means = compute_mean_metrics(results)
    print(f"📊 MEAN EVALUATION METRICS ({args.result_file})")
    for key, value in means.items():
        print(f"{key:20s}: {value}")


if __name__ == "__main__":
    main()
