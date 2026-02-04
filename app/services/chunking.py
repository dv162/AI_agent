from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.models.story import Chapter

class ChunkingService:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ".", " ", ""]
        )

    def split_text(self, content: str):
        """Chia nhỏ nội dung chương truyện."""
        return self.splitter.split_text(content)