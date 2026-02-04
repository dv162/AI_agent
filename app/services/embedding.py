import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

class EmbeddingService:
    def __init__(self, model_name="models/text-embedding-004"):
        self.model_name = model_name

    def get_embedding(self, text: str):
        result = genai.embed_content(
            model=self.model_name,
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']

    def get_embeddings_batch(self, texts: list[str]):
        result = genai.embed_content(
            model=self.model_name,
            content=texts,
            task_type="retrieval_document"
        )
        return result['embedding']