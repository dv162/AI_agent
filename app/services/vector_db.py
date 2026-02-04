from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from qdrant_client.models import Filter, FieldCondition, MatchValue
import os

class VectorDBService:
    def __init__(self):
        self.client = QdrantClient(path="storage/qdrant_db")
        self.collection_name = "story_chunks"
        self._ensure_collection()

    def _ensure_collection(self):
        collections = self.client.get_collections().collections
        exists = any(c.name == self.collection_name for c in collections)
        
        if not exists:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=768, distance=Distance.COSINE),
            )

    def upsert_chunks(self, ids, vectors, payloads):
        points = [
            PointStruct(id=idx, vector=vector, payload=payload)
            for idx, vector, payload in zip(ids, vectors, payloads)
        ]
        self.client.upsert(collection_name=self.collection_name, points=points)

    def search_top_k(self, vector, k: int = 5):
        search_result = self.client.search(
            collection_name=self.collection_name,
            query_vector=vector,
            limit=k
        )
        return search_result

    def search(self, query_vector: list, limit: int = 5):
        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            with_payload=True
        ).points 
        return results


    def search(self, query_vector: list, story_id: int, limit: int = 5):
        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=Filter(
                must=[
                    FieldCondition(key="story_id", match=MatchValue(value=story_id))
                ]
            ),
            limit=limit,
            with_payload=True
        ).points
        return results