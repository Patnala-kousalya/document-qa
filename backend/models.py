from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# Document Models
class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    message: str

class DocumentStatus(BaseModel):
    document_id: str
    status: str  # 'processing', 'completed', 'failed'

class TextChunk(BaseModel):
    chunk_id: int
    text: str

class DocumentChunks(BaseModel):
    document_id: str
    chunks: List[TextChunk]

# Conversation Models
class ConversationMessage(BaseModel):
    role: str  # 'user' or 'assistant'
    content: str

class ConversationHistory(BaseModel):
    session_id: str
    history: List[ConversationMessage]

# Q&A Models
class SourceChunk(BaseModel):
    document_id: str
    chunk_id: int
    text: str

class TokenUsage(BaseModel):
    prompt_tokens: int
    candidates_tokens: int
    total_tokens: int

class AskRequest(BaseModel):
    session_id: str
    document_ids: List[str]
    question: str

class AskResponse(BaseModel):
    answer: str
    session_id: str
    source_chunks: List[SourceChunk]
    batch_size: int
    tokens_used: TokenUsage

# Health Check Model
class HealthResponse(BaseModel):
    status: str
