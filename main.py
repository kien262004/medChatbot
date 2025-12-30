from query.store.store_pipeline import StorePipeline

# =====================================================
# TEST
# =====================================================
if __name__ == "__main__":
    store_pipeline = StorePipeline()
    print(store_pipeline.query("Liệt kê các nhà cung cấp của nhà thuốc"))
# from query.medical_query_pipeline import MedicalQueryPipeline

# # Khởi tạo pipeline RAG
# pipeline = MedicalQueryPipeline(max_retries=3)

# # Xử lý câu hỏi người dùng
# user_query = "Tôi bị đau bụng thì nên dùng thuốc gì?"
# result = pipeline.process_query(user_query)

# print(f"Câu trả lời: {result.answer}")
# print(f"Nguồn: {result.sources}")
# print(f"Độ tin cậy: {result.confidence:.2f}")
