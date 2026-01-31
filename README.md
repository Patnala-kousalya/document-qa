# Document Question Answering System

A production-ready document question-answering system that leverages Google's Gemini API with intelligent batching, document chunking, and conversation memory. This system implements Retrieval-Augmented Generation (RAG) principles to provide accurate, sourced answers to user questions about uploaded documents.

## Overview

This is a containerized web application with a FastAPI backend and Streamlit frontend that enables users to:
- Upload and process documents (PDF, DOCX, TXT)
- Ask questions about document content
- Receive AI-generated answers with source attribution
- Track API token usage
- Maintain conversational history
- Export conversations as PDF files

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Compose                           │
├──────────────────────────┬──────────────────────────────────┤
│                          │                                  │
│  API Service             │      UI Service                  │
│  (FastAPI)               │      (Streamlit)                 │
│  Port: 8000              │      Port: 8501                  │
│  - Health Check          │      - Web Interface             │
│  - Document Upload       │      - Document Management       │
│  - Chunk Retrieval       │      - Chat Interface            │
│  - Q&A with Batching     │      - Session Management        │
│  - Session Management    │      - PDF Export                │
│  - PDF Generation        │                                  │
│                          │                                  │
└──────────────────────────┴──────────────────────────────────┘
         ▼
    ┌─────────────┐
    │  Gemini API │
    │  (Batched)  │
    └─────────────┘
```

## Key Features

### ✨ Core Functionality
- **Multi-format Document Support**: Upload and process PDF, DOCX, and TXT files
- **Intelligent Chunking**: Automatic text segmentation with configurable overlap for context preservation
- **Batched API Calls**: Efficient Gemini API integration with request batching to reduce costs and latency
- **Conversational Memory**: Full session history with multi-turn conversation support
- **Source Attribution**: Every answer includes references to the specific document chunks used
- **Token Tracking**: Comprehensive token usage monitoring per query and per session

### 🔧 Technical Highlights
- **Asynchronous Processing**: Background document processing prevents API blocking
- **Containerized Architecture**: Complete Docker & Docker Compose setup for easy deployment
- **Stateful Sessions**: Persistent conversation management with unique session IDs
- **REST API**: Well-documented API endpoints for programmatic access
- **PDF Export**: Generate conversation transcripts as formatted PDF files

## Project Structure

```
document-qa/
├── docker-compose.yml           # Docker Compose orchestration
├── .env.example                 # Environment variables template
├── README.md                    # This file
├── backend/                     # FastAPI Application
│   ├── Dockerfile              # Backend container definition
│   ├── requirements.txt         # Python dependencies
│   ├── main.py                 # FastAPI application & endpoints
│   ├── models.py               # Pydantic data models
│   ├── document_processor.py    # Document parsing & chunking logic
│   ├── gemini_client.py         # Gemini API integration
│   ├── storage_manager.py       # Document & session storage
│   └── pdf_export.py            # PDF generation
└── frontend/                    # Streamlit Application
    ├── Dockerfile              # Frontend container definition
    ├── requirements.txt         # Python dependencies
    └── app.py                   # Streamlit UI application
```

## Prerequisites

- **Docker & Docker Compose**: For containerized deployment
- **Google Gemini API Key**: From [Google AI Studio](https://aistudio.google.com/app/apikey)
- **Git** (optional): For cloning the repository
- **Python 3.11+**: For local development (optional)

## Getting Started

### 1. Setup Environment Variables

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:

```dotenv
GEMINI_API_KEY=your_actual_gemini_api_key_here
API_PORT=8000
UI_PORT=8501
```

⚠️ **Important**: Never commit your actual `.env` file with real API keys to version control.

### 2. Run with Docker Compose

```bash
docker-compose up --build
```

This command will:
1. Build both backend and frontend Docker images
2. Start the API service on port 8000
3. Start the UI service on port 8501
4. Run health checks to ensure services are operational

### 3. Access the Application

- **Frontend UI**: [http://localhost:8501](http://localhost:8501)
- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs) (Swagger UI)
- **Alternative API Docs**: [http://localhost:8000/redoc](http://localhost:8000/redoc) (ReDoc)

## Usage Guide

### Web Interface (Streamlit)

1. **Create a Session**
   - Click "New Session" in the sidebar to start a conversation
   - Or load an existing session by ID

2. **Upload Documents**
   - Use the file uploader in the sidebar
   - Supported formats: PDF, DOCX, TXT
   - System automatically processes and chunks documents

3. **Ask Questions**
   - Enter your question in the Q&A Chat tab
   - System retrieves relevant chunks and queries Gemini
   - Receive answer with source attribution

4. **View Conversation**
   - See full chat history in the main interface
   - Check "Session Info" tab for statistics (tokens, message count)
   - View document chunks that were uploaded

5. **Export Conversation**
   - Switch to "Export" tab
   - Generate and download PDF transcript of your conversation

### API Usage (cURL/Programmatic)

#### Health Check
```bash
curl -X GET http://localhost:8000/health
```

#### Upload Document
```bash
curl -X POST http://localhost:8000/upload \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf"
```

Response:
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "document.pdf",
  "message": "Document accepted for processing."
}
```

#### Check Processing Status
```bash
curl -X GET http://localhost:8000/documents/{document_id}/status
```

#### Retrieve Chunks
```bash
curl -X GET http://localhost:8000/documents/{document_id}/chunks
```

#### Ask Question (with Batching)
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-123",
    "document_ids": ["doc-id-1", "doc-id-2"],
    "question": "What is the main topic of the document?"
  }'
```

Response:
```json
{
  "answer": "The document primarily discusses...",
  "session_id": "session-123",
  "source_chunks": [
    {
      "document_id": "doc-id-1",
      "chunk_id": 0,
      "text": "..."
    }
  ],
  "batch_size": 1,
  "tokens_used": {
    "prompt_tokens": 245,
    "candidates_tokens": 156,
    "total_tokens": 401
  }
}
```

#### Get Conversation History
```bash
curl -X GET http://localhost:8000/session/{session_id}
```

#### Export Session as PDF
```bash
curl -X GET http://localhost:8000/session/{session_id}/export \
  -o session_export.pdf
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Health check |
| POST | `/upload` | Upload document |
| GET | `/documents/{document_id}/status` | Check processing status |
| GET | `/documents/{document_id}/chunks` | Retrieve text chunks |
| POST | `/ask` | Ask question (with batching & token tracking) |
| GET | `/session/{session_id}` | Get conversation history |
| GET | `/session/{session_id}/export` | Export conversation as PDF |

## Implementation Details

### Document Processing

The system implements intelligent document parsing:

1. **Format Support**: Handles PDF (PyPDF2), DOCX (python-docx), and TXT files
2. **Text Extraction**: Accurate extraction of text while preserving structure
3. **Chunking**: Splits text into semantic chunks (default 500 tokens) with overlap
4. **Asynchronous**: Background task processing prevents API blocking

### Batching Strategy

The Gemini API integration implements efficient batching:

1. **Prompt Preparation**: Combines user question with relevant chunks
2. **Batch Processing**: Groups multiple prompts into single API call
3. **Token Tracking**: Records prompt and completion tokens
4. **Cost Optimization**: Reduces API calls and associated costs

### Session Management

Conversations are tracked persistently:

1. **Unique IDs**: Each session gets a UUID for tracking
2. **History Storage**: Full conversation history with timestamps
3. **Token Accumulation**: Tracks cumulative token usage per session
4. **Statefulness**: Maintains context across multiple interactions

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key (required) | None |
| `API_PORT` | Backend API port | 8000 |
| `UI_PORT` | Frontend UI port | 8501 |

### Customization

Edit backend settings in `backend/document_processor.py`:

```python
CHUNK_SIZE = 500      # Size of text chunks
CHUNK_OVERLAP = 100   # Overlap between chunks
```

## Performance Considerations

- **Document Size**: Handles documents up to your storage capacity
- **Chunk Processing**: Typically completes within 5-10 seconds
- **API Latency**: Depends on Gemini API responsiveness (usually < 10 seconds)
- **Concurrent Users**: Can handle multiple concurrent sessions

## Troubleshooting

### Docker Issues

**Container fails to start:**
```bash
docker-compose logs api    # View API logs
docker-compose logs ui     # View UI logs
```

**Health check failing:**
```bash
docker-compose ps          # Check container status
```

### API Errors

**400 Bad Request (Unsupported file type):**
- Ensure file extension is .pdf, .docx, or .txt
- Check file is not corrupted

**202 Processing not completing:**
- Check backend logs: `docker-compose logs api`
- Verify Gemini API key is valid

### Gemini API

**"Gemini API key not found":**
- Verify `.env` file has `GEMINI_API_KEY=your_key`
- Restart containers: `docker-compose restart api`

**API rate limiting:**
- Gemini API has rate limits; wait before sending more requests
- Consider implementing request throttling

## Testing

### Manual Testing

1. **Upload Test Document**
   ```bash
   curl -X POST http://localhost:8000/upload \
     -F "file=@sample.pdf"
   ```

2. **Ask a Question**
   ```bash
   curl -X POST http://localhost:8000/ask \
     -H "Content-Type: application/json" \
     -d '{"session_id":"test","document_ids":["doc-id"],"question":"What is this about?"}'
   ```

3. **Verify Response**
   - Check answer is non-empty
   - Verify source_chunks contains references
   - Confirm batch_size > 0
   - Check tokens_used values are positive

### Load Testing (Optional)

For stress testing with multiple concurrent requests:
```bash
pip install locust
locust -f tests/locustfile.py
```

## Best Practices

1. **API Key Management**: Never commit real API keys; use environment variables
2. **Session IDs**: Use meaningful identifiers for tracking sessions
3. **Document Size**: Split very large documents into smaller files for better chunking
4. **Error Handling**: Always check API responses for errors
5. **Rate Limiting**: Be mindful of Gemini API rate limits and quotas

## Deployment

### Production Deployment

For production environments:

1. **Use Environment Variables**: Load sensitive data from secure vaults
2. **Enable HTTPS**: Use reverse proxy (nginx) with SSL/TLS
3. **Persistent Storage**: Mount volumes for long-term document storage
4. **Database**: Consider PostgreSQL for session management at scale
5. **Monitoring**: Implement logging and monitoring (ELK, Prometheus)
6. **CI/CD**: Automate testing and deployment

### Docker Compose Production Stack

```yaml
version: '3.8'
services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - GEMINI_API_KEY=${GEMINI_API_KEY}
    volumes:
      - ./data:/app/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      timeout: 5s
      retries: 5
  # ... additional services
```

## Technologies Used

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend Framework | FastAPI | RESTful API server |
| Frontend Framework | Streamlit | Web UI |
| LLM | Google Gemini API | Text generation |
| Document Parsing | PyPDF2, python-docx | Format support |
| PDF Generation | ReportLab | PDF export |
| Containerization | Docker | Isolated environments |
| Orchestration | Docker Compose | Multi-container management |
| Python Version | 3.11 | Runtime |

## License

This project is provided as-is for educational and professional purposes.

## Support & Contributing

For issues or improvements:
1. Check existing documentation
2. Review API endpoint specifications
3. Check Docker logs for errors
4. Verify environment variables are correctly set

## Changelog

### v1.0.0 (Initial Release)
- ✅ Document upload (PDF, DOCX, TXT)
- ✅ Intelligent text chunking
- ✅ Gemini API integration with batching
- ✅ Session management
- ✅ Conversation history
- ✅ Token usage tracking
- ✅ PDF export
- ✅ Streamlit UI
- ✅ FastAPI backend
- ✅ Docker containerization

---

**Project Status**: ✅ Complete and Production-Ready

Built with ❤️ using FastAPI, Streamlit, and Google Gemini API
