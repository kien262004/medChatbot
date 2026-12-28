"""Giao diện chatbot y tế sử dụng Gradio cho medChatbot."""

import logging
import os
from typing import List, Tuple

import gradio as gr

from query.config import load_env
from query.medical_query_pipeline import MedicalQueryPipeline

load_env()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

_pipeline: MedicalQueryPipeline | None = None


def get_pipeline() -> MedicalQueryPipeline:
    """Lazy-initialize MedicalQueryPipeline so importing the module does not trigger model loads."""
    global _pipeline
    if _pipeline is None:
        _pipeline = MedicalQueryPipeline(max_retries=3)
    return _pipeline


def format_answer(answer_text: str, sources: List[str], confidence: float) -> str:
    """Format câu trả lời kèm nguồn tham khảo và chỉ báo độ tin cậy."""
    formatted = answer_text

    if sources:
        formatted += "\n\n**📚 Nguồn tham khảo:**\n"
        for idx, source in enumerate(sources, start=1):
            formatted += f"{idx}. {source}\n"

    confidence_percent = confidence * 100
    confidence_emoji = "🟢" if confidence >= 0.7 else "🟡" if confidence >= 0.5 else "🔴"
    formatted += f"\n{confidence_emoji} **Độ tin cậy:** {confidence_percent:.1f}%"
    return formatted


def chat_with_bot(
    message: str,
    history: List[Tuple[str, str]],
) -> Tuple[str, List[Tuple[str, str]]]:
    """Xử lý tin nhắn người dùng và cập nhật lịch sử hội thoại."""
    if not message or not message.strip():
        return "", history

    try:
        logger.info("User query: %s", message)
        result = get_pipeline().process_query(message)
        bot_response = format_answer(result.answer, result.sources, result.confidence)
        history.append((message, bot_response))
        logger.info("Bot response generated with confidence: %.2f", result.confidence)
        return "", history
    except Exception as exc:
        logger.error("Error processing query: %s", exc, exc_info=True)
        error_message = (
            "Xin lỗi, đã xảy ra lỗi khi xử lý câu hỏi của bạn. Vui lòng thử lại.\n\n"
            f"Lỗi: {exc}"
        )
        history.append((message, error_message))
        return "", history


def clear_chat() -> Tuple[str, List]:
    """Xóa lịch sử trò chuyện."""
    return "", []


def create_interface() -> gr.Blocks:
    """Khởi tạo giao diện Gradio cho medChatbot."""
    custom_css = """
    .gradio-container {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    """

    with gr.Blocks(title="Chatbot Y Tế - medChatbot", theme=gr.themes.Soft(), css=custom_css) as demo:
        gr.Markdown(
            """
            # 🏥 Chatbot Y Tế - medChatbot

            Chào mừng bạn đến với chatbot tư vấn y tế thông minh! Tôi có thể giúp bạn:
            - Tìm hiểu thông tin về thuốc và cách sử dụng
            - Tư vấn về triệu chứng bệnh
            - Hướng dẫn về liều lượng và tác dụng phụ

            **Lưu ý:** Thông tin chỉ mang tính chất tham khảo, không thay thế cho tư vấn y tế chuyên nghiệp.
            """
        )

        chatbot = gr.Chatbot(
            label="Cuộc trò chuyện",
            height=500,
            show_label=True,
            avatar_images=(None, "🏥"),
            type="tuples",
        )

        with gr.Row():
            msg = gr.Textbox(
                label="Nhập câu hỏi của bạn",
                placeholder="Ví dụ: Tôi bị đau bụng thì nên dùng thuốc gì?",
                scale=4,
                lines=2,
            )
            submit_btn = gr.Button("Gửi 📤", variant="primary", scale=1)

        with gr.Row():
            clear_btn = gr.Button("Xóa lịch sử 🗑️", variant="secondary")

        gr.Markdown(
            """
            ---
            ### ℹ️ Thông tin hệ thống
            - **LLM:** Google Gemini (`gemini-2.5-flash-lite`) / Cerebras (Llama 3.3, Qwen 3, GPT-OSS)
            - **Embedding:** `AITeamVN/Vietnamese_Embedding_v2`
            - **Kiến trúc:** Query Splitting + Qdrant RAG + Self-Evaluation + Web Search Fallback
            """
        )

        msg.submit(chat_with_bot, inputs=[msg, chatbot], outputs=[msg, chatbot])
        submit_btn.click(chat_with_bot, inputs=[msg, chatbot], outputs=[msg, chatbot])
        clear_btn.click(clear_chat, outputs=[msg, chatbot])

    return demo


if __name__ == "__main__":
    host = os.getenv("GRADIO_HOST", "0.0.0.0")
    port = int(os.getenv("GRADIO_PORT", "7860"))
    logger.info("Khởi động medChatbot tại http://%s:%d", host, port)
    app = create_interface()
    app.launch(server_name=host, server_port=port, share=False, show_error=True)
