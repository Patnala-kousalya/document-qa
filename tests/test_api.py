"""
Integration tests for the Document QA API
"""
import pytest
import requests
import json
import time
import tempfile
import os
from pathlib import Path

API_URL = "http://localhost:8000"

class TestHealthEndpoint:
    """Test health check endpoint"""
    
    def test_health_check(self):
        """Verify health endpoint returns 200"""
        response = requests.get(f"{API_URL}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"

class TestDocumentUpload:
    """Test document upload functionality"""
    
    def test_upload_pdf(self):
        """Test PDF upload"""
        # Create a minimal PDF for testing
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            # Write minimal PDF content
            f.write(b"%PDF-1.4\n1 0 obj\n<</Type /Catalog>>\nendobj\nxref\ntrailer\n<</Root 1 0 R>>\nstartxref\n0\n%%EOF")
            temp_path = f.name
        
        try:
            with open(temp_path, 'rb') as f:
                files = {'file': ('test.pdf', f)}
                response = requests.post(f"{API_URL}/upload", files=files)
            
            assert response.status_code == 202
            data = response.json()
            assert "document_id" in data
            assert data["filename"] == "test.pdf"
            assert "processing" in data["message"].lower()
        finally:
            os.unlink(temp_path)
    
    def test_upload_txt(self):
        """Test TXT upload"""
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode='w') as f:
            f.write("This is a test document for testing the QA system.")
            temp_path = f.name
        
        try:
            with open(temp_path, 'rb') as f:
                files = {'file': ('test.txt', f)}
                response = requests.post(f"{API_URL}/upload", files=files)
            
            assert response.status_code == 202
            data = response.json()
            assert "document_id" in data
            assert data["filename"] == "test.txt"
        finally:
            os.unlink(temp_path)
    
    def test_upload_unsupported_format(self):
        """Test upload of unsupported file type"""
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(b"fake image data")
            temp_path = f.name
        
        try:
            with open(temp_path, 'rb') as f:
                files = {'file': ('test.jpg', f)}
                response = requests.post(f"{API_URL}/upload", files=files)
            
            assert response.status_code == 400
        finally:
            os.unlink(temp_path)

class TestDocumentProcessing:
    """Test document processing endpoints"""
    
    @pytest.fixture
    def uploaded_document(self):
        """Upload a test document"""
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode='w') as f:
            f.write("The quick brown fox jumps over the lazy dog. " * 20)
            temp_path = f.name
        
        try:
            with open(temp_path, 'rb') as f:
                files = {'file': ('test.txt', f)}
                response = requests.post(f"{API_URL}/upload", files=files)
            
            assert response.status_code == 202
            return response.json()["document_id"]
        finally:
            os.unlink(temp_path)
    
    def test_document_status(self, uploaded_document):
        """Test document status endpoint"""
        doc_id = uploaded_document
        
        # Check status
        response = requests.get(f"{API_URL}/documents/{doc_id}/status")
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == doc_id
        assert data["status"] in ["processing", "completed"]
    
    def test_document_chunks(self, uploaded_document):
        """Test document chunks endpoint"""
        doc_id = uploaded_document
        
        # Wait for processing to complete
        for _ in range(30):
            status_response = requests.get(f"{API_URL}/documents/{doc_id}/status")
            if status_response.json()["status"] == "completed":
                break
            time.sleep(1)
        
        # Get chunks
        response = requests.get(f"{API_URL}/documents/{doc_id}/chunks")
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == doc_id
        assert "chunks" in data
        assert len(data["chunks"]) > 0
        assert "chunk_id" in data["chunks"][0]
        assert "text" in data["chunks"][0]

class TestQAEndpoint:
    """Test Q&A endpoint with batching"""
    
    @pytest.fixture
    def setup_with_document(self):
        """Setup with a document"""
        # Create and upload a document
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode='w') as f:
            f.write("""
            Paris is the capital of France. It is known for the Eiffel Tower.
            The Eiffel Tower was built in 1889 for the World Fair.
            France is located in Western Europe and has a population of about 67 million.
            """ * 5)
            temp_path = f.name
        
        try:
            with open(temp_path, 'rb') as f:
                files = {'file': ('test.txt', f)}
                response = requests.post(f"{API_URL}/upload", files=files)
            
            doc_id = response.json()["document_id"]
            
            # Wait for processing
            for _ in range(30):
                status_response = requests.get(f"{API_URL}/documents/{doc_id}/status")
                if status_response.json()["status"] == "completed":
                    break
                time.sleep(1)
            
            yield doc_id
        finally:
            os.unlink(temp_path)
    
    def test_ask_question(self, setup_with_document):
        """Test asking a question"""
        doc_id = setup_with_document
        session_id = "test_session_001"
        
        response = requests.post(f"{API_URL}/ask", json={
            "session_id": session_id,
            "document_ids": [doc_id],
            "question": "What is the capital of France?"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert data["session_id"] == session_id
        assert "source_chunks" in data
        assert "batch_size" in data
        assert data["batch_size"] > 0
        assert "tokens_used" in data
        assert data["tokens_used"]["total_tokens"] > 0

class TestSessionManagement:
    """Test session endpoints"""
    
    def test_session_history(self):
        """Test getting session history"""
        session_id = "test_session_002"
        
        # Get history (should return empty on first call)
        response = requests.get(f"{API_URL}/session/{session_id}")
        assert response.status_code in [200, 404]  # May or may not exist

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
