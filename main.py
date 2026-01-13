from query.store.store_pipeline import StorePipeline
import cv2

# =====================================================
# TEST
# =====================================================
if __name__ == "__main__":
    store_pipeline = StorePipeline()
    res = store_pipeline.query("Vẽ thống kê số lần các nhà cung cấp của nhà thuốc")['image']
    cv2.imwrite('image.jpg', res)
# from query.medical_query_pipeline import MedicalQueryPipeline

# # Khởi tạo pipeline RAG
# pipeline = MedicalQueryPipeline(max_retries=3)

# # Xử lý câu hỏi người dùng
# user_query = "Tôi bị đau bụng thì nên dùng thuốc gì?"
# result = pipeline.process_query(user_query)

# print(f"Câu trả lời: {result.answer}")
# print(f"Nguồn: {result.sources}")
# print(f"Độ tin cậy: {result.confidence:.2f}")
