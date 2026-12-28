"""Unified CLI runner for evaluating Native, Rerank, and Rerank+Split RAG pipelines."""

import argparse
import json
import logging
from pathlib import Path
import time
from typing import Any, Dict, List

from langchain_core.prompts import ChatPromptTemplate

from query.core import (
    LLMEvalResult,
    SplitQueryEval,
    get_cross_encoder,
    get_embedding_model,
    get_llm,
)
from query.medical.medical_rag import (
    MedicalNativeRAG,
    MedicalRerankRAG,
    MedicalRerankUpdateRAG,
)
from query.prompt_templates import EVAL_PROMPT
from .metrics import compute_mean_metrics, mrr, precision_at_k, recall_at_k

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("medchatbot-eval")


def load_eval_dataset(path: Path) -> List[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def build_rag(mode: str, rephrase_model: str = "qwen3"):
    """Instantiate the requested RAG strategy."""
    embedder = get_embedding_model()

    if mode == "native":
        return MedicalNativeRAG(embedder=embedder)

    reranker = get_cross_encoder()
    if mode == "rerank":
        return MedicalRerankRAG(embedder=embedder, reranker=reranker)

    if mode == "rerank_split":
        rephrase_llm = get_llm(rephrase_model).with_structured_output(SplitQueryEval)
        rephrase_prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "Bạn là chuyên gia phân tích câu hỏi. Hãy viết lại câu hỏi của người dùng, "
                "nếu cần thiết phân tách thành các câu nhỏ hơn để mỗi nội dung riêng biệt nằm trong 1 câu.",
            ),
            ("human", "Câu hỏi: {query}"),
        ])
        rephrase_chain = rephrase_prompt | rephrase_llm
        return MedicalRerankUpdateRAG(
            embedder=embedder,
            reranker=reranker,
            chain=rephrase_chain,
        )

    raise ValueError(f"Unsupported evaluation mode: {mode}")


def evaluate_rag(
    dataset_path: Path,
    mode: str = "rerank",
    output_dir: Path = Path("result"),
    k1: int = 20,
    k2: int = 5,
    sleep_seconds: float = 10.0,
    answer_model: str = "llama3",
    eval_model: str = "openai-oss",
    rephrase_model: str = "qwen3",
) -> List[Dict[str, Any]]:
    """Run RAG evaluation with checkpointing and LLM-as-a-judge scoring."""
    mode_dir = output_dir / mode
    mode_dir.mkdir(parents=True, exist_ok=True)

    stem = dataset_path.stem
    checkpoint_file = mode_dir / f"{stem}_checkpoint.json"
    final_result_file = mode_dir / f"{stem}.json"

    if checkpoint_file.exists():
        with checkpoint_file.open("r", encoding="utf-8") as f:
            results = json.load(f)
        done_queries = {r["query"] for r in results}
        logger.info("Resuming from checkpoint (%d samples done)", len(results))
    else:
        results = []
        done_queries = set()
        logger.info("Starting fresh evaluation for mode='%s', dataset='%s'", mode, dataset_path)

    rag = build_rag(mode=mode, rephrase_model=rephrase_model)
    answer_llm = get_llm(answer_model)
    eval_llm = get_llm(eval_model, temperature=0.0).with_structured_output(LLMEvalResult)

    answer_prompt = ChatPromptTemplate.from_messages([
        ("system", "Bạn là trợ lý y khoa. Chỉ sử dụng thông tin trong ngữ cảnh."),
        (
            "human",
            "Câu hỏi: {query}\n\n"
            "Ngữ cảnh:\n{context}\n\n"
            "Trả lời ngắn gọn, chính xác.",
        ),
    ])
    eval_prompt = ChatPromptTemplate.from_messages([
        ("system", "Bạn là chuyên gia đánh giá hệ thống hỏi–đáp y khoa."),
        ("human", EVAL_PROMPT),
    ])

    answer_chain = answer_prompt | answer_llm
    eval_chain = eval_prompt | eval_llm

    dataset = load_eval_dataset(dataset_path)

    for idx, sample in enumerate(dataset):
        query = sample["question"]
        if query in done_queries:
            logger.info("SKIP [%d] already evaluated", idx)
            continue

        relevant_chunks = sample.get("ground_truth_chunk_ids", [])
        logger.info("SAMPLE %d | Query: %s", idx, query)

        try:
            if mode == "native":
                hits = rag.query(query, limit=k2)
            else:
                hits = rag.query(query, limit1=k1, limit2=k2)

            time.sleep(1)
            retrieved_ids = [hit.id for hit in hits]
            context = "\n\n".join(hit.payload.get("text", "") for hit in hits)

            retrieval_metrics = {
                "recall@k": recall_at_k(retrieved_ids, relevant_chunks),
                "precision@k": precision_at_k(retrieved_ids, relevant_chunks),
                "mrr": mrr(retrieved_ids, relevant_chunks),
            }
            logger.info("[RETRIEVAL] %s", retrieval_metrics)

            answer_msg = answer_chain.invoke({"query": query, "context": context})
            answer_text = answer_msg.content.strip()

            eval_res = eval_chain.invoke({
                "query": query,
                "context": context,
                "answer": answer_text,
            })

            logger.info(
                "[EVAL] context=%.2f faithfulness=%.2f correctness=%d",
                eval_res.context_relevance.context_relevance,
                eval_res.faithfulness.faithfulness,
                eval_res.correctness.correctness,
            )

            results.append({
                "query": query,
                "retrieval": retrieval_metrics,
                "context_relevance": eval_res.context_relevance.context_relevance,
                "faithfulness": eval_res.faithfulness.faithfulness,
                "correctness": eval_res.correctness.correctness,
                "answer": answer_text,
                "retrieved_ids": retrieved_ids,
                "reason_context_relevance": eval_res.context_relevance.reason,
                "reason_faithfulness": eval_res.faithfulness.reason,
                "reason_correctness": eval_res.correctness.reason,
            })

            with checkpoint_file.open("w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

            if sleep_seconds > 0:
                time.sleep(sleep_seconds)

        except Exception as exc:
            logger.exception("ERROR at sample %d: %s — skipping", idx, exc)
            continue

    with final_result_file.open("w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    means = compute_mean_metrics(results)
    logger.info("Finished evaluation. Saved to %s | Mean metrics: %s", final_result_file, means)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy đánh giá các pipeline RAG của medChatbot.")
    parser.add_argument(
        "--mode",
        choices=["native", "rerank", "rerank_split"],
        default="rerank",
        help="Chế độ RAG cần đánh giá (mặc định: rerank)",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        required=True,
        help="Đường dẫn file JSON bộ dữ liệu đánh giá (ví dụ: data/about_1_drug.json)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("result"),
        help="Thư mục lưu kết quả và checkpoint (mặc định: result)",
    )
    parser.add_argument("--k1", type=int, default=20, help="Số lượng candidate lấy từ Qdrant trước khi rerank")
    parser.add_argument("--k2", type=int, default=5, help="Số lượng kết quả cuối cùng sau retrieval/rerank")
    parser.add_argument("--sleep", type=float, default=10.0, help="Thời gian nghỉ (giây) giữa các mẫu")
    parser.add_argument("--answer-model", default="llama3", help="Alias LLM sinh câu trả lời")
    parser.add_argument("--eval-model", default="openai-oss", help="Alias LLM chấm điểm")
    parser.add_argument("--rephrase-model", default="qwen3", help="Alias LLM tách/viết lại câu hỏi")

    args = parser.parse_args()
    evaluate_rag(
        dataset_path=args.dataset,
        mode=args.mode,
        output_dir=args.output_dir,
        k1=args.k1,
        k2=args.k2,
        sleep_seconds=args.sleep,
        answer_model=args.answer_model,
        eval_model=args.eval_model,
        rephrase_model=args.rephrase_model,
    )


if __name__ == "__main__":
    main()
