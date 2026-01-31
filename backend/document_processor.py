import os
import PyPDF2
from docx import Document
from typing import List
import re

class DocumentProcessor:
    """Handle document parsing and chunking"""
    
    CHUNK_SIZE = 500  # tokens approximately
    CHUNK_OVERLAP = 100
    
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """Extract text from PDF file"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text()
        except Exception as e:
            raise Exception(f"Error extracting PDF: {str(e)}")
        return text
    
    @staticmethod
    def extract_text_from_docx(file_path: str) -> str:
        """Extract text from DOCX file"""
        text = ""
        try:
            doc = Document(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        except Exception as e:
            raise Exception(f"Error extracting DOCX: {str(e)}")
        return text
    
    @staticmethod
    def extract_text_from_txt(file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
        except Exception as e:
            raise Exception(f"Error extracting TXT: {str(e)}")
        return text
    
    @classmethod
    def extract_text(cls, file_path: str, file_type: str) -> str:
        """Extract text based on file type"""
        if file_type == "pdf":
            return cls.extract_text_from_pdf(file_path)
        elif file_type == "docx":
            return cls.extract_text_from_docx(file_path)
        elif file_type == "txt":
            return cls.extract_text_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    @staticmethod
    def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
        """Split text into chunks with overlap"""
        # Split by sentences first
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        current_chunk = ""
        current_word_count = 0
        
        for sentence in sentences:
            words = sentence.split()
            sentence_word_count = len(words)
            
            if current_word_count + sentence_word_count <= chunk_size:
                current_chunk += sentence + " "
                current_word_count += sentence_word_count
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                # Start new chunk with overlap
                if len(chunks) > 0:
                    # Include some previous context
                    prev_sentences = " ".join(chunks[-1].split()[-overlap//10:]) if overlap > 0 else ""
                    current_chunk = (prev_sentences + " " + sentence).strip() + " "
                    current_word_count = len(current_chunk.split())
                else:
                    current_chunk = sentence + " "
                    current_word_count = sentence_word_count
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
