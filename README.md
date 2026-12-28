# 🏥 medChatbot

**medChatbot** là hệ thống trợ lý AI thông minh cho lĩnh vực dược phẩm và quản lý nhà thuốc, kết hợp **RAG (Retrieval-Augmented Generation)** với **Qdrant**, **Cross-Encoder Reranking**, **Self-Evaluation + Web Search Fallback**, và **Text-to-SQL + trực quan hóa dữ liệu** trên SQLite.

---

## ✨ Tính năng chính

- **Định tuyến câu hỏi thông minh (`Router`)**: Tự động phân loại câu hỏi người dùng sang nhánh kiến thức y tế (`medical_knowledge`) hoặc nhánh dữ liệu kho/bán hàng nhà thuốc (`store_database`).
- **Nhánh tư vấn y tế (`MedicalQueryPipeline`)**:
  - Phân tách câu hỏi phức tạp thành nhiều câu hỏi con (`SplitQueryHandler`).
  - Truy xuất ngữ cảnh từ vector database **Qdrant** với embedding tiếng Việt (`AITeamVN/Vietnamese_Embedding_v2`) và hỗ trợ reranking (`BAAI/bge-reranker-v2-m3`).
  - Tự đánh giá chất lượng câu trả lời (`EvalAnswerHandler`) và thử lại khi chưa đạt yêu cầu.
  - Tự động chuyển sang **Web Search + Crawling + FAISS retrieval** (`MedicalSearch`) nếu Qdrant không có đủ thông tin.
  - Tổng hợp đa nguồn (`SummaryHandler`) và định dạng câu trả lời cuối kèm trích dẫn & điểm tin cậy (`FinalAnswerHandler`).
- **Nhánh dữ liệu nhà thuốc (`StorePipeline`)**:
  - Sinh truy vấn SQLite an toàn (chỉ cho phép `SELECT`/`WITH`) từ ngôn ngữ tự nhiên.
  - Tự động trả lời dạng bảng/văn bản hoặc vẽ biểu đồ (`line`, `bar`, `pie`) bằng Matplotlib.
- **Đa mô hình LLM**: Hỗ trợ Google Gemini (`gemini-2.5-flash-lite`) và các mô hình qua Cerebras API (`llama-3.3-70b`, `qwen-3-32b`, `gpt-oss-120b`).
- **Giao diện web & CLI**: Tích hợp sẵn giao diện chatbot **Gradio** (`chatbot_app.py`) và giao diện dòng lệnh (`main.py`).
- **Bộ công cụ đánh giá RAG (`evaluation/`)**: Hỗ trợ đánh giá các chiến lược `native`, `rerank`, `rerank_split` theo `Recall@k`, `Precision@k`, `MRR` và LLM-as-a-Judge (`context_relevance`, `faithfulness`, `correctness`) kèm checkpoint/resume.

---

## 🏗️ Kiến trúc hệ thống

```mermaid
flowchart TD
    U[User Query] --> R[Router]
    R -->|medical_knowledge| SQ[SplitQueryHandler]
    R -->|store_database| SP[StorePipeline]

    SQ --> Q1[Sub-queries K]
    Q1 --> RAG[Qdrant RAG + Answer]
    RAG --> EV[EvalAnswerHandler]
    EV -->|Đạt yêu cầu| SUM[SummaryHandler]
    EV -->|Thử lại < max_retries| RAG
    EV -->|Chưa đạt / Không có RAG| WS[Web Search + Playwright + FAISS]
    WS --> SUM
    SUM --> FA[FinalAnswerHandler]

    SP --> SQL[SQLite Read-Only Query]
    SQL -->|Text / Table| SA[Store Answer]
    SQL -->|Chart| CH[Matplotlib Chart]
```

---

## 📁 Cấu trúc thư mục

```text
medChatbot/
├── chatbot_app.py              # Giao diện chatbot web sử dụng Gradio
├── main.py                     # CLI entrypoint (chế độ auto / medical / store)
├── requirements.txt            # Danh sách thư viện Python
├── .env.example                # Mẫu cấu hình biến môi trường
├── query/                      # Mã nguồn lõi của medChatbot
│   ├── agent.py                # MedChatbotPipeline điều phối Router + Medical + Store
│   ├── medical_query_pipeline.py # Pipeline RAG y tế đầy đủ (Split -> RAG -> Eval -> Search -> Final)
│   ├── split_query.py          # Tách câu hỏi phức tạp thành câu hỏi con
│   ├── eval_answer.py          # Đánh giá chất lượng câu trả lời RAG
│   ├── summary.py              # Tổng hợp câu trả lời từ nhiều nguồn
│   ├── final_answer.py         # Chuẩn hóa câu trả lời cuối cùng
│   ├── config/                 # Quản lý đường dẫn và biến môi trường (.env)
│   ├── core/                   # LLM factory, Embedding/Reranker, Qdrant client, Pydantic schemas
│   ├── medical/                # Các chiến lược RAG (Native, Rerank, Rerank+Split) & Web Search
│   ├── router/                 # Bộ định tuyến câu hỏi (medical_knowledge vs store_database)
│   ├── store/                  # Text-to-SQL trên SQLite và vẽ biểu đồ
│   └── prompt_templates/       # Prompt templates cho các module
├── evaluation/                 # Bộ công cụ đánh giá RAG
│   ├── runner.py               # CLI chạy đánh giá (native / rerank / rerank_split)
│   └── metrics.py              # Tính Recall@k, Precision@k, MRR và tổng hợp kết quả
├── sqlite-db/                  # Công cụ khởi tạo cơ sở dữ liệu kho thuốc SQLite
│   ├── requirements.txt
│   └── src/
│       ├── init.py             # Định nghĩa schema & import CSV
│       └── main.py             # Script tạo database/drug-warehouse.db
├── data/                       # Bộ dữ liệu đánh giá (JSON)
│   └── alt_eval/               # Phiên bản dữ liệu đánh giá bổ sung (symptom, listing)
└── tests/                      # Unit tests offline & manual smoke tests
    ├── test_unit.py
    ├── manual_medical_pipeline.py
    └── manual_split_eval.py
```

---

## ⚙️ Cài đặt & Cấu hình

### 1. Yêu cầu hệ thống

- Python `>= 3.10` (khuyến nghị Python 3.12)
- Tài khoản / API key cho **Google Gemini** và/hoặc **Cerebras**
- Instance **Qdrant** chứa collection dữ liệu thuốc đã được index

### 2. Cài đặt thư viện

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium      # Cần thiết cho nhánh Web Search fallback
```

### 3. Cấu hình biến môi trường

Sao chép file mẫu `.env.example` thành `.env` và điền thông tin tương ứng:

```bash
cp .env.example .env
```

Nội dung file `.env`:

```env
GOOGLE_API_KEY=your_google_api_key_here
CEREBRAS_API_KEY=your_cerebras_api_key_here

QDRANT_URL=https://your-qdrant-instance.qdrant.io
QDRANT_API_KEY=your_qdrant_api_key_here
COLLECTION_NAME=medical_drugs

# Tùy chọn
DEFAULT_LLM_MODEL=gemini
EMBEDDING_MODEL_NAME=AITeamVN/Vietnamese_Embedding_v2
RERANKER_MODEL_NAME=BAAI/bge-reranker-v2-m3
```

### 4. Khởi tạo SQLite Database (tùy chọn cho nhánh Store)

Đặt các file CSV (`suppliers.csv`, `medicines.csv`, `imports.csv`, `import_items.csv`, `inventory.csv`) vào thư mục `sqlite-db/data/`, sau đó chạy:

```bash
python sqlite-db/src/main.py
```

Database sẽ được tạo tại `sqlite-db/database/drug-warehouse.db`.

---

## 🚀 Hướng dẫn sử dụng

### 1. Chạy giao diện Chatbot (Gradio)

```bash
python chatbot_app.py
```

Mặc định ứng dụng chạy tại `http://0.0.0.0:7860` (có thể tùy chỉnh bằng `GRADIO_HOST` và `GRADIO_PORT`).

### 2. Chạy qua dòng lệnh (CLI)

```bash
# Tự động định tuyến (Router -> Medical hoặc Store)
python main.py "Tôi bị đau bụng thì nên dùng thuốc gì?"

# Chạy trực tiếp nhánh y tế (RAG + Web Search)
python main.py --mode medical "Công dụng và liều dùng của Paracetamol?"

# Chạy trực tiếp nhánh dữ liệu nhà thuốc (SQLite + Biểu đồ)
python main.py --mode store "Vẽ thống kê số lần nhập hàng theo nhà cung cấp" --output-image output/suppliers.png
```

### 3. Sử dụng trong mã Python

```python
from query import MedChatbotPipeline

agent = MedChatbotPipeline(max_retries=3)
response = agent.process_query("Tôi bị sốt và đau đầu nên dùng thuốc gì?")

print("Route:", response.route)
print("Câu trả lời:", response.answer)
print("Nguồn:", response.sources)
print("Độ tin cậy:", response.confidence)
```

---

## 📊 Đánh giá hệ thống RAG

Package `evaluation` cho phép so sánh 3 chiến lược RAG:
- `native`: Dense retrieval trực tiếp từ Qdrant (`MedicalNativeRAG`).
- `rerank`: Dense retrieval (`k1`) + Cross-Encoder reranking (`k2`) (`MedicalRerankRAG`).
- `rerank_split`: Phân tách/viết lại câu hỏi + Multi-query retrieval + Cross-Encoder reranking (`MedicalRerankUpdateRAG`).

### Chạy đánh giá

```bash
python -m evaluation.runner \
  --mode rerank \
  --dataset data/about_1_drug.json \
  --output-dir result \
  --k1 20 \
  --k2 5 \
  --sleep 10
```

Quá trình đánh giá tự động lưu checkpoint sau mỗi mẫu vào `result/<mode>/<dataset>_checkpoint.json` để có thể tiếp tục nếu bị gián đoạn.

### Tổng hợp chỉ số trung bình

```bash
python -m evaluation.metrics result/rerank/about_1_drug.json
```

---

## 🧪 Kiểm thử

### Unit tests (chạy offline, không cần API key)

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

### Smoke tests (cần cấu hình `.env` và Qdrant)

```bash
python -m tests.manual_split_eval
python -m tests.manual_medical_pipeline
```

---

## ⚠️ Lưu ý y khoa

Thông tin do **medChatbot** cung cấp chỉ mang tính chất tham khảo, hỗ trợ tra cứu và học tập; **không thay thế** cho chẩn đoán, kê đơn hay tư vấn y khoa chuyên nghiệp từ bác sĩ hoặc dược sĩ.
