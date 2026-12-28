"""CLI entrypoint for medChatbot (auto-routed, medical RAG, or store SQLite)."""

import argparse
import logging
from pathlib import Path

from query import MedChatbotPipeline, MedicalQueryPipeline, StorePipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


def main() -> None:
    parser = argparse.ArgumentParser(description="medChatbot CLI")
    parser.add_argument(
        "query",
        help="Câu hỏi cần xử lý",
    )
    parser.add_argument(
        "--mode",
        choices=["auto", "medical", "store"],
        default="auto",
        help="Chế độ chạy: auto (router), medical (RAG + Web Search), hoặc store (SQLite)",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Số lần thử tối đa cho nhánh RAG y tế (mặc định: 3)",
    )
    parser.add_argument(
        "--output-image",
        type=Path,
        default=Path("output/chart.png"),
        help="Đường dẫn lưu biểu đồ nếu nhánh store sinh ảnh (mặc định: output/chart.png)",
    )
    args = parser.parse_args()

    if args.mode == "medical":
        pipeline = MedicalQueryPipeline(max_retries=args.max_retries)
        res = pipeline.process_query(args.query)
        print(f"\nCâu trả lời:\n{res.answer}")
        print(f"\nNguồn: {', '.join(res.sources) if res.sources else 'Không có'}")
        print(f"Độ tin cậy: {res.confidence:.2f}")
        return

    if args.mode == "store":
        pipeline = StorePipeline()
        res = pipeline.query(args.query)
        print(f"\nSQL: {res.get('sql')}")
        print(f"Kết quả:\n{res['text']}")
        if res.get("is_image") and res.get("image") is not None:
            import cv2

            args.output_image.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(args.output_image), res["image"])
            print(f"Đã lưu biểu đồ tại: {args.output_image}")
        return

    agent = MedChatbotPipeline(max_retries=args.max_retries)
    res = agent.process_query(args.query)
    print(f"\n[Route: {res.route}]")
    print(f"Câu trả lời:\n{res.answer}")
    if res.sources:
        print(f"\nNguồn: {', '.join(res.sources)}")
    print(f"Độ tin cậy: {res.confidence:.2f}")
    if res.is_image and res.image is not None:
        import cv2

        args.output_image.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(args.output_image), res.image)
        print(f"Đã lưu biểu đồ tại: {args.output_image}")


if __name__ == "__main__":
    main()
