"""
Giao diện chatbot y tế sử dụng Gradio
"""
import gradio as gr
import sys
import os
from typing import Tuple, List
import logging
from dotenv import load_dotenv

# Load .env file từ thư mục MedAgent
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=env_path)

# Thêm thư mục hiện tại vào path để import
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from query.medical_query_pipeline import MedicalQueryPipeline

# Cấu hình logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Khởi tạo pipeline
pipeline = MedicalQueryPipeline(max_retries=3)

# Lưu lịch sử chat
chat_history = []


def format_answer(answer_text: str, sources: List[str], confidence: float) -> str:
    """
    Format câu trả lời với thông tin nguồn và độ tin cậy.
    
    Args:
        answer_text: Nội dung câu trả lời
        sources: Danh sách nguồn tham khảo
        confidence: Độ tin cậy (0-1)
        
    Returns:
        str: Câu trả lời đã được format
    """
    formatted = answer_text
    
    # Thêm thông tin nguồn nếu có
    if sources:
        formatted += "\n\n**📚 Nguồn tham khảo:**\n"
        for i, source in enumerate(sources, 1):
            formatted += f"{i}. {source}\n"
    
    # Thêm độ tin cậy
    confidence_percent = confidence * 100
    confidence_emoji = "🟢" if confidence >= 0.7 else "🟡" if confidence >= 0.5 else "🔴"
    formatted += f"\n{confidence_emoji} **Độ tin cậy:** {confidence_percent:.1f}%"
    
    return formatted


def chat_with_bot(message: str, history: List[Tuple[str, str]]) -> Tuple[str, List[Tuple[str, str]]]:
    """
    Xử lý tin nhắn từ người dùng và trả về phản hồi từ chatbot.
    
    Args:
        message: Tin nhắn từ người dùng
        history: Lịch sử chat (list of tuples (user_message, bot_response))
        
    Returns:
        Tuple[str, List[Tuple[str, str]]]: (empty string để clear input, updated history)
    """
    if not message or not message.strip():
        return "", history
    
    try:
        # Xử lý câu hỏi qua pipeline
        logger.info(f"User query: {message}")
        result = pipeline.process_query(message)
        
        # Format câu trả lời
        bot_response = format_answer(
            result.answer,
            result.sources,
            result.confidence
        )
        
        # Cập nhật lịch sử
        history.append((message, bot_response))
        chat_history.extend(history)
        
        logger.info(f"Bot response generated with confidence: {result.confidence:.2f}")
        
        return "", history
        
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        error_message = f"Xin lỗi, đã xảy ra lỗi khi xử lý câu hỏi của bạn. Vui lòng thử lại.\n\nLỗi: {str(e)}"
        history.append((message, error_message))
        return "", history


def clear_chat() -> Tuple[str, List]:
    """
    Xóa lịch sử chat.
    
    Returns:
        Tuple[str, List]: (empty string, empty list)
    """
    chat_history.clear()
    return "", []


def create_interface():
    """
    Tạo giao diện Gradio cho chatbot.
    
    Returns:
        gr.Blocks: Gradio interface
    """
    # Custom CSS để làm đẹp giao diện
    custom_css = """
    .gradio-container {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    .chat-message {
        padding: 10px;
        border-radius: 10px;
        margin: 5px 0;
    }
    .user-message {
        background-color: #e3f2fd;
    }
    .bot-message {
        background-color: #f1f8e9;
    }
    """
    
    with gr.Blocks(title="Chatbot Y Tế - MedAgent", theme=gr.themes.Soft(), css=custom_css) as demo:
        # Header
        gr.Markdown(
            """
            # 🏥 Chatbot Y Tế - MedAgent
            
            Chào mừng bạn đến với chatbot tư vấn y tế thông minh! Tôi có thể giúp bạn:
            - Tìm hiểu thông tin về thuốc và cách sử dụng
            - Tư vấn về triệu chứng bệnh
            - Hướng dẫn về liều lượng và tác dụng phụ
            - Và nhiều câu hỏi y tế khác...
            
            **Lưu ý:** Thông tin chỉ mang tính chất tham khảo, không thay thế cho tư vấn y tế chuyên nghiệp.
            """,
            elem_classes=["header"]
        )
        
        # Chat interface
        chatbot = gr.Chatbot(
            label="Cuộc trò chuyện",
            height=500,
            show_label=True,
            avatar_images=(None, "🏥"),  # User avatar, Bot avatar
            type="tuples",  # Sử dụng format tuples (user_message, bot_response)
        )
        
        # Input và buttons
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
        
        # Footer với thông tin
        gr.Markdown(
            """
            ---
            ### ℹ️ Thông tin
            - **Model:** Google Gemini 2.5 Flash
            - **Embedding:** Google text-embedding-004
            - **Hệ thống:** RAG (Retrieval Augmented Generation) + Web Search
            """,
            elem_classes=["footer"]
        )
        
        # Event handlers
        msg.submit(
            chat_with_bot,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot]
        )
        
        submit_btn.click(
            chat_with_bot,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot]
        )
        
        clear_btn.click(
            clear_chat,
            outputs=[msg, chatbot]
        )
    
    return demo


if __name__ == "__main__":
    print("🚀 Đang khởi động Chatbot Y Tế...")
    print("📝 Đảm bảo bạn đã cấu hình GOOGLE_API_KEY trong file .env")
    print("🌐 Giao diện sẽ mở trong trình duyệt...")
    
    demo = create_interface()
    demo.launch(
        server_name="0.0.0.0",  # Cho phép truy cập từ mạng local
        server_port=7860,        # Port mặc định của Gradio
        share=False,            # Set True nếu muốn tạo public link
        show_error=True
    )

