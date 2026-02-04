from sqlmodel import SQLModel, Field, Relationship
from typing import List, Optional
from datetime import datetime

class Story(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    url: str = Field(unique=True)
    author: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    chapters: List["Chapter"] = Relationship(back_populates="story")

class Chapter(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    story_id: int = Field(foreign_key="story.id")
    chapter_number: float
    title: str
    content: str
    raw_url: str = Field(unique=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    story: Story = Relationship(back_populates="chapters")
    chunks: List["ChapterChunk"] = Relationship(back_populates="chapter")

class ChapterChunk(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    chapter_id: int = Field(foreign_key="chapter.id")
    content: str 
    chunk_index: int 
    
    chapter: Chapter = Relationship(back_populates="chunks")