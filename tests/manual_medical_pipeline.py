"""Manual end-to-end smoke test for MedicalQueryPipeline (requires configured .env)."""

from query.medical_query_pipeline import MedicalQueryPipeline


def main() -> None:
    pipeline = MedicalQueryPipeline(max_retries=3)
    queries = [
        "Tôi bị đau bụng thì nên dùng thuốc gì?",
        "Tôi muốn biết về thuốc Paracetamol: công dụng, liều lượng và tác dụng phụ",
        "Tôi bị sốt và đau đầu, nên dùng thuốc gì?",
    ]

    for idx, query in enumerate(queries, start=1):
        print("=" * 70)
        print(f"TEST CASE {idx}: {query}")
        result = pipeline.process_query(query)
        print(f"\nCâu trả lời:\n{result.answer}")
        print(f"\nNguồn: {', '.join(result.sources) if result.sources else 'Không có'}")
        print(f"Độ tin cậy: {result.confidence:.2f}\n")


if __name__ == "__main__":
    main()
