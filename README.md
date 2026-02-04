# AI Agent Crawler

Dự án AI Agent Crawler là một hệ thống thu thập dữ liệu truyện, xử lý, lưu trữ và cung cấp khả năng hỏi đáp (RAG) dựa trên nội dung đã thu thập.

## Tính năng chính

- **Crawl truyện**: Thu thập dữ liệu truyện từ các nguồn web (ví dụ demo trong code).
- **Lưu trữ**: Sử dụng PostgreSQL với SQLModel để lưu trữ thông tin truyện và chương.
- **Chunking**: Chia nhỏ nội dung chương thành các đoạn văn bản nhỏ hơn.
- **Embedding**: Tạo vector embeddings cho các đoạn văn bản để phục vụ tìm kiếm.
- **Vector DB**: Lưu trữ và truy vấn vector (dùng Qdrant hoặc giải pháp tương tự được tích hợp).
- **RAG (Retrieval-Augmented Generation)**: Hỏi đáp thông minh dựa trên nội dung truyện đã crawl.

## Yêu cầu hệ thống

- Python 3.8+
- PostgreSQL (database relational)
- Qdrant (vector database - nếu dự án dùng Qdrant server riêng, hoặc cấu hình embedded/local)
- Các biến môi trường được cấu hình đầy đủ.

## Cài đặt

1.  **Clone dự án:**
    ```bash
    git clone <repository-url>
    cd ai-agent-crawler
    ```

2.  **Tạo và kích hoạt Virtual Environment:**
    ```bash
    # Windows
    python -m venv venv
    .\venv\Scripts\activate

    # Linux/Mac
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Cài đặt dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Cấu hình môi trường (.env):**
    Tạo file `.env` tại thư mục gốc và điền các thông tin cần thiết (tham khảo code hoặc hỏi admin để lấy mẫu config). Ví dụ:
    ```env
    DATABASE_URL=postgresql://user:password@localhost/dbname
    # Các key khác cho Embedding, LLM provider, Vector DB...
    ```

## Cách chạy dự án

### 1. Chạy Crawl thử nghiệm (Manual Script)

File `test_run.py` dùng để kiểm tra luồng crawl cơ bản: khởi tạo DB, tạo truyện mẫu và lưu chương mẫu.

```bash
python test_run.py
```

### 2. Chạy API Server

Dự án sử dụng FastAPI. Để chạy server:

```bash
uvicorn app.main:app --reload
```
Server sẽ chạy tại `http://127.0.0.1:8000`.
Link tới API Docs: `http://127.0.0.1:8000/docs`.

## Workflow sử dụng API

Hệ thống hoạt động theo quy trình tuần tự sau để xây dựng dữ liệu cho Agent:

1.  **Thu thập dữ liệu (Crawl):**
    -   Gọi API `POST /crawl-full-story` với thông tin URL truyện.
    -   Hệ thống sẽ chạy background task để quét danh sách chương và nội dung từng chương.

    ```json
    POST /crawl-full-story
    {
      "story_title": "Tên Truyện",
      "story_url": "https://example.com/truyen-xyz",
      "chapter_list_selector": ".list-chapter a",
      "content_selector": ".chapter-c",
      "pagination_selector": "li.last a",
      "page_prefix": "trang-"
    }
    ```

2.  **Chia nhỏ dữ liệu (Chunking):**
    -   Sau khi crawl xong, gọi `POST /process-all-chunks`.
    -   Hệ thống sẽ chạy ngầm để chia nội dung các chương thành các "chunk" nhỏ.

3.  **Tạo Vector (Embedding):**
    -   Sau khi chunking xong, gọi `POST /embed-all-chunks`.
    -   Hệ thống sẽ sử dụng Embedding Model để chuyển đổi text thành vector và lưu vào Vector DB.

4.  **Hỏi đáp (Chat/RAG):**
    -   Sử dụng API `GET /ask` để hỏi về nội dung truyện.
    -   Hệ thống sẽ tìm kiếm chunk liên quan và trả lời câu hỏi.

    ```bash
    GET /ask?question=Nhân vật chính tên là gì?
    ```

## Cấu trúc thư mục

- `app/`: Mã nguồn chính.
    - `core/`: Cấu hình DB, settings.
    - `models/`: Định nghĩa các bảng Database (Story, Chapter, ...).
    - `crawler/`: Logic cào dữ liệu (Engine, Parser).
    - `services/`: Các logic nghiệp vụ (Chunking, Embedding, RAG, VectorDB).
    - `api/`: Các router phụ (nếu có).
    - `main.py`: Entry point của FastAPI App.
- `tests/`: Thư mục chứa unit tests.
- `test_run.py`: Script chạy test thủ công.
