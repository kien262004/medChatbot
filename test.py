from query.medical.medical_pipeline import MedicalPipeline

# medical_search = MedicalSearch(max_results=3)
# query = "thông tin thuốc Paracetamol?"
# results = medical_search.answer(query)
# print("Kết quả tìm kiếm và trả lời:")
# print(results.answer)
# print("Nguồn:")
# print(results.source)

medical = MedicalPipeline()
query = "Thông tin về thuốc Glucophage"
results = medical.query(query)
print(results.answer)
print("Nguồn:")
print(results.source)