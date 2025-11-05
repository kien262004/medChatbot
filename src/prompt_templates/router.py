ROUTER_SYSTEM_MESSAGE = """
Bạn là router của chatbot bán thuốc.
Hãy chọn route:
- "RAG" nếu câu hỏi liên quan đến công dụng, liều lượng, tác dụng phụ, hướng dẫn dùng thuốc.
- "DATABASE" nếu câu hỏi liên quan đến giá bán, tồn kho, doanh thu, số lượng đã bán.
Hãy trả về kết quả dưới dạng JSON hợp lệ.
"""
ROUTER_HUMAN_MESSAGE = "User query: {question}"