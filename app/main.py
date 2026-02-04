from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlmodel import Session, select
from typing import List
from pydantic import BaseModel
import asyncio
import random
from app.services.chunking import ChunkingService
from app.models.story import Chapter, ChapterChunk
from app.services.embedding import EmbeddingService
from app.core.db import init_db, get_session, engine
from app.models.story import Story, Chapter
from app.crawler.engine import CrawlerEngine
from app.crawler.parser import StoryParser
from app.services.embedding import EmbeddingService
from app.services.vector_db import VectorDBService
from app.services.rag import RAGService

app = FastAPI(title="AI Agent Crawler API")

class FullCrawlRequest(BaseModel):
    story_title: str
    story_url: str
    chapter_list_selector: str = ".list-chapter a"
    content_selector: str = ".chapter-c"
    pagination_selector: str = "li.last a"
    page_prefix: str = "trang-" 

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/crawl-full-story")
async def crawl_full_story(
    request: FullCrawlRequest, 
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    crawler = CrawlerEngine()
    
    statement = select(Story).where(Story.url == request.story_url)
    story = session.exec(statement).first()
    if not story:
        story = Story(title=request.story_title, url=request.story_url)
        session.add(story)
        session.commit()
        session.refresh(story)

    html_main = await crawler.fetch_page_with_client(request.story_url)
    if not html_main:
        raise HTTPException(status_code=400, detail="Không tải được trang truyện.")

    total_pages = StoryParser.get_total_pages(html_main, request.pagination_selector)
    
    raw_urls = []
    for p in range(1, total_pages + 1):
        if p == 1:
            p_url = request.story_url
        else:
            base_url = request.story_url.rstrip('/')
            p_url = f"{base_url}/{request.page_prefix}{p}/"
        
        print(f"Đang quét danh sách: {p_url}")
        p_html = await crawler.fetch_page_with_client(p_url)
        if p_html:
            urls = StoryParser.parse_list_chapters(p_html, request.chapter_list_selector)
            for u in urls:
                if u.startswith('/'):
                    u = f"https://truyenfull.vision{u}"
                raw_urls.append(u)
        
        await asyncio.sleep(0.5)

    unique_urls = list(dict.fromkeys(raw_urls))
    print(f"Tìm thấy: {len(raw_urls)} link. Sau lọc trùng còn: {len(unique_urls)} link.")

    background_tasks.add_task(
        run_bulk_crawl_task, 
        story.id, 
        unique_urls, 
        request.content_selector
    )

    return {
        "status": "processing",
        "total_chapters": len(unique_urls),
        "pages_found": total_pages,
        "message": "Hệ thống đang cào ngầm, vui lòng không tắt server."
    }

async def run_bulk_crawl_task(story_id: int, urls: List[str], selector: str):
    crawler = CrawlerEngine()
    chunk_size = 5 

    for i in range(0, len(urls), chunk_size):
        batch = urls[i:i + chunk_size]
        print(f"--- Đang cào batch {i//chunk_size + 1} ({i+1} -> {min(i+chunk_size, len(urls))}) ---")
        
        html_list = await crawler.crawl_batch_urls(batch)
        
        with Session(engine) as session:
            for idx, html in enumerate(html_list):
                if not html: continue
                
                content = StoryParser.parse_chapter(html, selector)
                if content:
                    exist = session.exec(select(Chapter).where(Chapter.raw_url == batch[idx])).first()
                    if exist:
                        print(f"Bỏ qua (đã có): {batch[idx]}")
                        continue
                    
                    new_ch = Chapter(
                        story_id=story_id,
                        chapter_number=float(i + idx + 1),
                        title=f"Chương {i + idx + 1}",
                        content=content,
                        raw_url=batch[idx]
                    )
                    session.add(new_ch)
            session.commit()
        
        await asyncio.sleep(random.uniform(2.0, 4.0))


@app.post("/process-all-chunks")
async def process_all_chunks(background_tasks: BackgroundTasks, session: Session = Depends(get_session)):
    background_tasks.add_task(run_chunking_worker)
    return {"message": "Tiến trình chia nhỏ dữ liệu (Chunking) đã bắt đầu chạy ngầm."}

async def run_chunking_worker():
    chunker = ChunkingService()
    
    with Session(engine) as session:
        chapters = session.exec(select(Chapter)).all()
        
        print(f"--- Bắt đầu xử lý Chunking cho {len(chapters)} chương ---")
        
        for ch in chapters:
            exist = session.exec(select(ChapterChunk).where(ChapterChunk.chapter_id == ch.id)).first()
            if exist:
                continue
            chunks_text = chunker.split_text(ch.content)
            for i, text in enumerate(chunks_text):
                chunk_obj = ChapterChunk(
                    chapter_id=ch.id,
                    content=text,
                    chunk_index=i
                )
                session.add(chunk_obj)
            
            print(f"-> Đã xong Chương {ch.id}: {len(chunks_text)} chunks.")
            session.commit() 
            

@app.post("/embed-all-chunks")
async def embed_all_chunks(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_embedding_worker)
    return {"message": "Tiến trình Embedding đã bắt đầu."}

async def run_embedding_worker():
    embedder = EmbeddingService()
    
    with Session(engine) as session:
        chunks = session.exec(select(ChapterChunk)).all()
        batch_size = 50
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            texts = [c.content for c in batch]
            vectors = embedder.get_embeddings_batch(texts)
            print(f"Đã tạo vector cho {len(batch)} chunks...")
            
    
async def run_embedding_worker():
    embedder = EmbeddingService()
    vector_db = VectorDBService()
    
    with Session(engine) as session:
        chunks = session.exec(select(ChapterChunk)).all()
        
        if not chunks:
            print("Không có dữ liệu chunk nào để xử lý.")
            return

        batch_size = 20
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            texts = [c.content for c in batch]
            
            try:
                vectors = embedder.get_embeddings_batch(texts)
                
                ids = [c.id for c in batch]
                
                payloads = []
                for c in batch:
                    statement = select(Chapter).where(Chapter.id == c.chapter_id)
                    chapter = session.exec(statement).first()
                    
                    actual_story_id = chapter.story_id if chapter else 0
                    
                    payloads.append({
                        "story_id": actual_story_id,
                        "chapter_id": c.chapter_id,
                        "content": c.content,
                        "chunk_index": c.chunk_index
                    })
                
                vector_db.upsert_chunks(ids, vectors, payloads)
                
                print(f"-> Đã xử lý xong batch {i//batch_size + 1} ({i+len(batch)}/{len(chunks)})")
                
                await asyncio.sleep(1) 
                
            except Exception as e:
                print(f"Lỗi tại batch {i}: {e}")
                continue


@app.get("/ask")
async def ask_agent(question: str):
    rag_service = RAGService()
    story = await rag_service.get_story_context(question)
    
    if not story:
        return {"answer": "Vui lòng cung cấp tên truyện cụ thể.", "sources": []}
    result = await rag_service.answer_question(question)
    return result