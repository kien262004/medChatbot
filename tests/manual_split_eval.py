"""Manual smoke test for SplitQueryHandler and EvalAnswerHandler (requires configured .env)."""

from query.eval_answer import EvalAnswerHandler
from query.split_query import SplitQueryHandler


def main() -> None:
    split_handler = SplitQueryHandler()
    for query in [
        "Tôi bị đau bụng thì nên dùng thuốc gì?",
        "Tôi muốn biết về thuốc Paracetamol: công dụng, liều lượng, tác dụng phụ và giá bán",
    ]:
        result = split_handler.split(query)
        print(f"\nCâu hỏi gốc: {query}")
        print(f"Các câu hỏi con ({len(result.queries)}): {result.queries}")
        print(f"Lý do: {result.reasoning}")

    eval_handler = EvalAnswerHandler(max_tries=3)
    sample_query = "Tôi bị đau bụng thì nên dùng thuốc gì?"
    good_answer = (
        "Để giảm đau bụng, bạn có thể tham khảo Paracetamol hoặc các thuốc phù hợp theo chỉ định. "
        "Nếu đau kéo dài hoặc nghiêm trọng, hãy đi khám bác sĩ."
    )
    for label, ans, tries in [
        ("Câu trả lời tốt", good_answer, 1),
        ("Câu trả lời chưa đạt (lần 1)", "Tôi không biết.", 1),
        ("Câu trả lời chưa đạt (đạt max_tries)", "Tôi không biết.", 3),
    ]:
        ev = eval_handler.evaluate(sample_query, ans, try_count=tries)
        print(f"\n[{label}] satisfactory={ev.is_satisfactory}, score={ev.score:.2f}, retry={ev.should_retry}")


if __name__ == "__main__":
    main()
