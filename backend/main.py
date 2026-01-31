import os
import shutil
import re
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from typing import List
import tempfile

from models import (
    HealthResponse, DocumentUploadResponse, DocumentStatus, 
    DocumentChunks, TextChunk, AskRequest, AskResponse, SourceChunk,
    TokenUsage, ConversationHistory, ConversationMessage
)
from document_processor import DocumentProcessor
from gemini_client import GeminiClient
from storage_manager import StorageManager
from pdf_export import PDFExporter

# Initialize FastAPI app
app = FastAPI(title="Document QA API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY environment variable not set")

gemini_client = GeminiClient(api_key)
storage = StorageManager()

# Constants
ALLOWED_EXTENSIONS = {"pdf", "txt", "docx"}

# ==================== HEALTH ENDPOINT ====================

@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint"""
    return HealthResponse(status="ok")

# ==================== DOCUMENT UPLOAD ====================

@app.post("/upload", response_model=DocumentUploadResponse, status_code=202)
async def upload_document(file: UploadFile = File(...), background_tasks: BackgroundTasks = BackgroundTasks()):
    """Upload a document for processing"""
    
    # Validate file extension
    file_extension = file.filename.split('.')[-1].lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not supported. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Generate document ID
    document_id = storage.generate_document_id()
    
    # Save metadata
    storage.save_document_metadata(document_id, file.filename, status="processing")
    
    # Save file temporarily and process in background
    temp_dir = tempfile.mkdtemp()
    temp_file = os.path.join(temp_dir, file.filename)
    
    with open(temp_file, 'wb') as f:
        content = await file.read()
        f.write(content)
    
    # Add background task to process the document
    background_tasks.add_task(process_document, document_id, temp_file, file_extension)
    
    return DocumentUploadResponse(
        document_id=document_id,
        filename=file.filename,
        message="Document accepted for processing."
    )

# ==================== DOCUMENT PROCESSING ====================

def process_document(document_id: str, file_path: str, file_type: str):
    """Background task to process document"""
    try:
        # Extract text
        text = DocumentProcessor.extract_text(file_path, file_type)
        
        # Chunk text
        chunks = DocumentProcessor.chunk_text(text)
        
        # Save chunks
        storage.save_document_chunks(document_id, chunks)
        
        # Update status
        storage.update_document_status(document_id, "completed")
    except Exception as e:
        storage.update_document_status(document_id, "failed")
    finally:
        # Clean up temp file
        if os.path.exists(file_path):
            os.remove(file_path)
        parent_dir = os.path.dirname(file_path)
        if os.path.exists(parent_dir):
            try:
                os.rmdir(parent_dir)
            except:
                pass

# ==================== DOCUMENT STATUS ====================

@app.get("/documents/{document_id}/status", response_model=DocumentStatus)
async def get_document_status(document_id: str):
    """Get document processing status"""
    metadata = storage.get_document_metadata(document_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return DocumentStatus(
        document_id=document_id,
        status=metadata["status"]
    )

# ==================== DOCUMENT CHUNKS ====================

@app.get("/documents/{document_id}/chunks", response_model=DocumentChunks)
async def get_document_chunks(document_id: str):
    """Get document text chunks"""
    metadata = storage.get_document_metadata(document_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if metadata["status"] != "completed":
        raise HTTPException(status_code=202, detail="Document still processing")
    
    chunks_data = storage.get_document_chunks(document_id)
    if not chunks_data:
        raise HTTPException(status_code=404, detail="Chunks not found")
    
    return DocumentChunks(
        document_id=document_id,
        chunks=[TextChunk(**chunk) for chunk in chunks_data["chunks"]]
    )

# ==================== Q&A WITH BATCHING ====================

def extract_chunk_ids_from_answer(answer: str) -> List[int]:
    """Extract chunk IDs referenced in the answer"""
    pattern = r'\[?CHUNK\s*(\d+)\]?'
    matches = re.findall(pattern, answer, re.IGNORECASE)
    return [int(m) for m in matches]

def retrieve_relevant_chunks(chunks: List[str], question: str, max_chunks: int = 5) -> List[int]:
    """Simple keyword-based retrieval of relevant chunks"""
    # Extract keywords from question
    keywords = question.lower().split()
    
    # Score chunks by keyword matches
    chunk_scores = []
    for i, chunk in enumerate(chunks):
        score = sum(1 for keyword in keywords if keyword in chunk.lower())
        chunk_scores.append((i, score))
    
    # Return top chunks
    chunk_scores.sort(key=lambda x: x[1], reverse=True)
    return [idx for idx, score in chunk_scores[:max_chunks] if score > 0]


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):

    all_chunks = []
    chunk_to_doc_mapping = {}

    for doc_id in request.document_ids:
        chunks_data = storage.get_document_chunks(doc_id)
        if chunks_data:
            for chunk_info in chunks_data["chunks"]:
                all_chunks.append(chunk_info["text"])
                chunk_to_doc_mapping[len(all_chunks) - 1] = (
                    doc_id,
                    chunk_info["chunk_id"],
                )

    if not all_chunks:
        raise HTTPException(status_code=400, detail="No document chunks available")

    # Retrieve relevant chunks
    relevant_chunk_indices = retrieve_relevant_chunks(all_chunks, request.question)
    if not relevant_chunk_indices:
        # If no keywords match, use first few chunks
        relevant_chunk_indices = list(range(min(5, len(all_chunks))))
    
    relevant_chunks = [all_chunks[i] for i in relevant_chunk_indices]
    
    # Get answer from Gemini
    try:
        answer, batch_size, token_usage = gemini_client.answer_question(
            request.question,
            relevant_chunks
        )
    except Exception as e:
        # Fallback if Gemini fails
        answer = f"Error generating answer: {str(e)}"
        batch_size = 0
        token_usage = {"prompt_tokens": 0, "candidates_tokens": 0, "total_tokens": 0}

    # Extract source chunks
    source_chunks = []
    for idx in relevant_chunk_indices:
        doc_id, original_chunk_id = chunk_to_doc_mapping.get(idx, (None, None))
        if doc_id:
            source_chunks.append(SourceChunk(
                document_id=doc_id,
                chunk_id=original_chunk_id,
                text=all_chunks[idx]
            ))

    storage.add_to_session_history(request.session_id, "user", request.question)
    storage.add_to_session_history(request.session_id, "assistant", answer)
    storage.update_session_tokens(request.session_id, token_usage["total_tokens"])

    return AskResponse(
        answer=answer,
        session_id=request.session_id,
        source_chunks=source_chunks,
        batch_size=batch_size,
        tokens_used=TokenUsage(**token_usage),
    )


    
    
# ==================== SESSION MANAGEMENT ====================

@app.get("/session/{session_id}", response_model=ConversationHistory)
async def get_session_history(session_id: str):
    """Get conversation history for a session"""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Filter out timestamps and return only role/content
    history = [
        ConversationMessage(role=msg["role"], content=msg["content"])
        for msg in session.get("history", [])
    ]
    
    return ConversationHistory(
        session_id=session_id,
        history=history
    )

# ==================== SESSION EXPORT ====================

@app.get("/session/{session_id}/export")
async def export_session_pdf(session_id: str):
    """Export session as PDF"""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Generate PDF
    pdf_exporter = PDFExporter()
    pdf_path = pdf_exporter.export_session(session)
    
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=session_{session_id}.pdf"}
    )

# ==================== ROOT ENDPOINT ====================

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Document QA API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "upload": "/upload",
            "status": "/documents/{document_id}/status",
            "chunks": "/documents/{document_id}/chunks",
            "ask": "/ask",
            "session": "/session/{session_id}",
            "export": "/session/{session_id}/export"
        }
    }

if __name__ == "__main__":
    port = int(os.getenv("API_PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
