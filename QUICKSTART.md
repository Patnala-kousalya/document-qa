# Quick Start Guide

This guide will help you get the Document QA System up and running quickly.

## Prerequisites

1. **Install Docker & Docker Compose**
   - [Docker Installation Guide](https://docs.docker.com/get-docker/)
   - [Docker Compose Installation](https://docs.docker.com/compose/install/)

2. **Get a Gemini API Key**
   - Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
   - Create a new API key
   - Copy the key for use in the next step

3. **Clone or Download the Repository**
   ```bash
   git clone <repository-url>
   cd document-qa
   ```

## Step 1: Configure Environment

Create a `.env` file by copying the example:

```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:

```dotenv
GEMINI_API_KEY=your_actual_api_key_here
API_PORT=8000
UI_PORT=8501
```

## Step 2: Start the Application

```bash
docker-compose up --build
```

Wait for both services to report "healthy" status.

Expected output:
```
api                   | ... health check passed
ui                    | ... health check passed
```

## Step 3: Access the Application

### Web Interface (Recommended)
Open your browser and go to: **http://localhost:8501**

### API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Step 4: Test the System

### Using the Web Interface

1. **Create a Session**
   - Click "New Session" button in the sidebar

2. **Upload a Sample Document**
   - Download [sample_document.txt](../samples/sample_document.txt)
   - Upload it using the file uploader

3. **Ask a Question**
   - Click on the Q&A Chat tab
   - Type a question like: "What is RAG?"
   - Click "Ask"
   - View the answer with source chunks

4. **View Statistics**
   - Go to "Session Info" tab
   - See token usage and message count

5. **Export Conversation**
   - Go to "Export" tab
   - Download PDF transcript

### Using cURL Commands

#### 1. Health Check
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "ok"}
```

#### 2. Upload Document
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@samples/sample_document.txt"
```

Save the `document_id` from the response.

#### 3. Check Processing Status
```bash
curl http://localhost:8000/documents/{document_id}/status
```

Wait until `status` is "completed".

#### 4. Get Document Chunks
```bash
curl http://localhost:8000/documents/{document_id}/chunks
```

#### 5. Ask a Question
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "my-session-001",
    "document_ids": ["your-document-id"],
    "question": "What is RAG?"
  }'
```

#### 6. Get Conversation History
```bash
curl http://localhost:8000/session/my-session-001
```

#### 7. Export PDF
```bash
curl http://localhost:8000/session/my-session-001/export \
  -o conversation.pdf
```

## Troubleshooting

### Application won't start
```bash
# Check logs
docker-compose logs api
docker-compose logs ui

# Clean up and retry
docker-compose down
docker-compose up --build
```

### "GEMINI_API_KEY not set"
- Verify `.env` file exists in project root
- Check API key is correct
- Restart containers: `docker-compose restart api`

### "Connection refused" when accessing UI
- Wait 30-60 seconds for containers to fully start
- Check health status: `docker-compose ps`
- Verify ports aren't in use: 8000, 8501

### Document upload fails
- Check file format is PDF, DOCX, or TXT
- Ensure file is not corrupted
- Check file size is reasonable

## Next Steps

1. **Read Full Documentation**: See [README.md](../README.md)
2. **Run Tests**: `docker-compose run api pytest`
3. **Customize Settings**: Edit `backend/document_processor.py`
4. **Deploy to Production**: Use Docker Compose for orchestration

## Sample Questions

Try these questions with the sample document:

1. "What is RAG and what are its benefits?"
2. "Describe the document processing pipeline"
3. "What document formats are supported?"
4. "How does batching improve efficiency?"
5. "What are the key components of the system?"

## Stop the Application

```bash
docker-compose down
```

To remove all data and images:
```bash
docker-compose down -v --rmi all
```

## Getting Help

- Check Docker logs: `docker-compose logs [service]`
- Review API documentation: http://localhost:8000/docs
- See [README.md](../README.md) for detailed documentation
