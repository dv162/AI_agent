import google.generativeai as genai
from sqlmodel import Session, select
from app.core.db import engine
from app.models.story import Story
from app.services.embedding import EmbeddingService
from app.services.vector_db import VectorDBService

class RAGService:
    def __init__(self):
        self.embedder = EmbeddingService()
        self.vector_db = VectorDBService()
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    async def get_story_context(self, question: str):
        with Session(engine) as session:
            stories = session.exec(select(Story)).all()
            if not stories:
                return None
            
            story_list_str = "\n".join([f"- {s.title}" for s in stories])
            
            prompt = f"""
            Danh sách truyện:
            {story_list_str}

            Câu hỏi: "{question}"
            Dựa vào danh sách, trả về CHÍNH XÁC tên bộ truyện đang được hỏi. 
            Nếu không rõ, trả về 'None'. Không giải thích thêm.
            """
            
            response = self.model.generate_content(prompt)
            detected_title = response.text.strip()
            
            statement = select(Story).where(Story.title == detected_title)
            return session.exec(statement).first()

    async def answer_question(self, question: str):
        story = await self.get_story_context(question)
        
        if not story:
            return {"answer": "Tôi không tìm thấy truyện này trong thư viện.", "sources": []}

        query_vector = self.embedder.get_embedding(question)
        search_results = self.vector_db.search(query_vector, story_id=story.id, limit=5)
        
        context_parts = [res.payload['content'] for res in search_results]
        context_text = "\n\n---\n\n".join(context_parts)
        
        final_prompt = f"""
            Bạn là một người kể chuyện (Storyteller) có phong cách am hiểu sâu sắc về bộ truyện "{story.title}". 
            Nhiệm vụ của bạn là dựa vào các đoạn trích dẫn được cung cấp để tái hiện lại toàn bộ diễn biến của chương truyện này một cách chi tiết và đầy đủ nhất.

            DANH SÁCH TRÍCH DẪN NỘI DUNG (Dữ liệu thô từ chương truyện):
            {context_text}

            CÂU HỎI CỦA ĐỘC GIẢ: "{question}"

            YÊU CẦU CỰC KỲ QUAN TRỌNG:
            1. TÁI HIỆN TRỌN VẸN: Đừng chỉ tóm tắt sơ sài. Hãy sử dụng TẤT CẢ các chi tiết có trong trích dẫn để kể lại. Từ bối cảnh, lời thoại cho đến những suy nghĩ nội tâm của nhân vật.
            2. TRÌNH TỰ THỜI GIAN: Sắp xếp các đoạn trích dẫn theo đúng thứ tự diễn biến của chương truyện (từ lúc bắt đầu đến khi kết thúc chương).
            3. KHÔNG CẮT XÉN: Nếu trích dẫn có nói về các nhân vật phụ (như bà mẹ) hay các vật dụng (như máy may), hãy lồng ghép chúng vào như một phần không thể thiếu của câu chuyện.
            4. VĂN PHONG TIỂU THUYẾT: Viết như một chương truyện hoàn chỉnh. Tuyệt đối không dùng các từ ngữ như "Trích dẫn cho thấy", "Nội dung đề cập". Hãy để câu chuyện tự tuôn chảy.
            5. CẢM XÚC: Chú trọng mô tả thái độ của Tô Tô (sự kích động, khuôn mặt đỏ bừng) và sự bối rối, cứng nhắc nhưng ấm áp của Lận Đông Hà.

            TRẢ LỜI (Hãy kể lại toàn bộ chương truyện một cách sống động):
            """
        
        response = self.model.generate_content(final_prompt)
        return {"story_found": story.title, "answer": response.text, "sources": context_parts}