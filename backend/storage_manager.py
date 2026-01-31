import os
import json
import uuid
from typing import Dict, List, Optional
from datetime import datetime

class StorageManager:
    """Manage document and session storage"""
    
    def __init__(self, storage_dir: str = "/tmp/document_qa"):
        self.storage_dir = storage_dir
        self.documents_dir = os.path.join(storage_dir, "documents")
        self.sessions_dir = os.path.join(storage_dir, "sessions")
        
        # Create directories if they don't exist
        os.makedirs(self.documents_dir, exist_ok=True)
        os.makedirs(self.sessions_dir, exist_ok=True)
    
    def generate_document_id(self) -> str:
        """Generate a unique document ID"""
        return str(uuid.uuid4())
    
    def generate_session_id(self) -> str:
        """Generate a unique session ID"""
        return str(uuid.uuid4())
    
    def save_document_metadata(self, document_id: str, filename: str, status: str = "processing") -> Dict:
        """Save document metadata"""
        doc_metadata = {
            "document_id": document_id,
            "filename": filename,
            "status": status,
            "created_at": datetime.now().isoformat()
        }
        
        metadata_file = os.path.join(self.documents_dir, f"{document_id}_metadata.json")
        with open(metadata_file, 'w') as f:
            json.dump(doc_metadata, f)
        
        return doc_metadata
    
    def get_document_metadata(self, document_id: str) -> Optional[Dict]:
        """Get document metadata"""
        metadata_file = os.path.join(self.documents_dir, f"{document_id}_metadata.json")
        if os.path.exists(metadata_file):
            with open(metadata_file, 'r') as f:
                return json.load(f)
        return None
    
    def update_document_status(self, document_id: str, status: str) -> None:
        """Update document processing status"""
        metadata = self.get_document_metadata(document_id)
        if metadata:
            metadata["status"] = status
            metadata["updated_at"] = datetime.now().isoformat()
            metadata_file = os.path.join(self.documents_dir, f"{document_id}_metadata.json")
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f)
    
    def save_document_chunks(self, document_id: str, chunks: List[str]) -> None:
        """Save document chunks"""
        chunks_data = {
            "document_id": document_id,
            "chunks": [{"chunk_id": i, "text": chunk} for i, chunk in enumerate(chunks)]
        }
        
        chunks_file = os.path.join(self.documents_dir, f"{document_id}_chunks.json")
        with open(chunks_file, 'w') as f:
            json.dump(chunks_data, f)
    
    def get_document_chunks(self, document_id: str) -> Optional[Dict]:
        """Get document chunks"""
        chunks_file = os.path.join(self.documents_dir, f"{document_id}_chunks.json")
        if os.path.exists(chunks_file):
            with open(chunks_file, 'r') as f:
                return json.load(f)
        return None
    
    def save_session(self, session_id: str, document_ids: List[str]) -> Dict:
        """Save session metadata"""
        session_data = {
            "session_id": session_id,
            "document_ids": document_ids,
            "history": [],
            "created_at": datetime.now().isoformat(),
            "total_tokens": 0
        }
        
        session_file = os.path.join(self.sessions_dir, f"{session_id}.json")
        with open(session_file, 'w') as f:
            json.dump(session_data, f)
        
        return session_data
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session data"""
        session_file = os.path.join(self.sessions_dir, f"{session_id}.json")
        if os.path.exists(session_file):
            with open(session_file, 'r') as f:
                return json.load(f)
        return None
    
    def add_to_session_history(self, session_id: str, role: str, content: str) -> None:
        """Add message to session history"""
        session = self.get_session(session_id)
        if session:
            session["history"].append({
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat()
            })
            session_file = os.path.join(self.sessions_dir, f"{session_id}.json")
            with open(session_file, 'w') as f:
                json.dump(session, f)
    
    def update_session_tokens(self, session_id: str, token_count: int) -> None:
        """Update total tokens used in session"""
        session = self.get_session(session_id)
        if session:
            session["total_tokens"] = session.get("total_tokens", 0) + token_count
            session_file = os.path.join(self.sessions_dir, f"{session_id}.json")
            with open(session_file, 'w') as f:
                json.dump(session, f)
