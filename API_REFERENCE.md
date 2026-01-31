# API Reference

Complete API documentation for the Document QA System.

## Base URL
```
http://localhost:8000
```

## Health Check

### GET /health
Health check endpoint to verify API is running.

**Response (200 OK)**
```json
{
  "status": "ok"
}
```

---

## Document Management

### POST /upload
Upload a document for processing.

**Request**
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: File in `file` field

**Example**
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf"
```

**Response (202 Accepted)**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "document.pdf",
  "message": "Document accepted for processing."
}
```

**Error Response (400 Bad Request)**
```json
{
  "detail": "File type not supported. Allowed: pdf, txt, docx"
}
```

**Supported Formats**
- `.pdf` - PDF documents
- `.txt` - Plain text files
- `.docx` - Microsoft Word documents

---

### GET /documents/{document_id}/status
Check the processing status of an uploaded document.

**Request**
- Method: `GET`
- URL: `/documents/{document_id}/status`

**Example**
```bash
curl http://localhost:8000/documents/550e8400-e29b-41d4-a716-446655440000/status
```

**Response (200 OK)**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed"
}
```

**Status Values**
- `processing` - Document is being processed
- `completed` - Processing finished successfully
- `failed` - Processing encountered an error

**Error Response (404 Not Found)**
```json
{
  "detail": "Document not found"
}
```

---

### GET /documents/{document_id}/chunks
Retrieve text chunks of a processed document.

**Request**
- Method: `GET`
- URL: `/documents/{document_id}/chunks`

**Example**
```bash
curl http://localhost:8000/documents/550e8400-e29b-41d4-a716-446655440000/chunks
```

**Response (200 OK)**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "chunks": [
    {
      "chunk_id": 0,
      "text": "The quick brown fox jumps over the lazy dog..."
    },
    {
      "chunk_id": 1,
      "text": "Another chunk of text from the document..."
    }
  ]
}
```

**Error Responses**
- `404` - Document not found
- `202` - Document still processing

---

## Question & Answering

### POST /ask
Ask a question about uploaded documents with batched Gemini API calls.

**Request Body**
```json
{
  "session_id": "string",
  "document_ids": ["string"],
  "question": "string"
}
```

**Parameters**
- `session_id` (string, required): Unique session identifier
- `document_ids` (array, required): List of document IDs to query
- `question` (string, required): The question to answer

**Example**
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-001",
    "document_ids": ["550e8400-e29b-41d4-a716-446655440000"],
    "question": "What is the main topic of the document?"
  }'
```

**Response (200 OK)**
```json
{
  "answer": "The main topic of the document is...",
  "session_id": "session-001",
  "source_chunks": [
    {
      "document_id": "550e8400-e29b-41d4-a716-446655440000",
      "chunk_id": 0,
      "text": "The quick brown fox..."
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

**Response Fields**
- `answer` (string): Generated answer to the question
- `session_id` (string): The session ID from the request
- `source_chunks` (array): Chunks referenced in the answer
- `batch_size` (integer): Number of prompts in the API batch
- `tokens_used` (object): Token consumption details
  - `prompt_tokens` (integer): Tokens in the input prompt
  - `candidates_tokens` (integer): Tokens in the generated output
  - `total_tokens` (integer): Total tokens consumed

**Error Response (400 Bad Request)**
```json
{
  "detail": "No document chunks available"
}
```

---

## Session Management

### GET /session/{session_id}
Retrieve conversation history for a session.

**Request**
- Method: `GET`
- URL: `/session/{session_id}`

**Example**
```bash
curl http://localhost:8000/session/session-001
```

**Response (200 OK)**
```json
{
  "session_id": "session-001",
  "history": [
    {
      "role": "user",
      "content": "What is the main topic?"
    },
    {
      "role": "assistant",
      "content": "The main topic is..."
    },
    {
      "role": "user",
      "content": "Tell me more about it"
    },
    {
      "role": "assistant",
      "content": "More details about..."
    }
  ]
}
```

**Response Fields**
- `session_id` (string): The session ID
- `history` (array): Array of messages
  - `role` (string): Either "user" or "assistant"
  - `content` (string): Message content

**Error Response (404 Not Found)**
```json
{
  "detail": "Session not found"
}
```

---

### GET /session/{session_id}/export
Export a conversation session as a PDF file.

**Request**
- Method: `GET`
- URL: `/session/{session_id}/export`

**Example**
```bash
curl http://localhost:8000/session/session-001/export \
  -o conversation.pdf
```

**Response (200 OK)**
- Content-Type: `application/pdf`
- Content-Disposition: `attachment; filename="session_session-001.pdf"`
- Body: Binary PDF file content

**Error Response (404 Not Found)**
```json
{
  "detail": "Session not found"
}
```

---

## Root Endpoint

### GET /
API information and available endpoints.

**Request**
```bash
curl http://localhost:8000/
```

**Response (200 OK)**
```json
{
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
```

---

## Error Handling

All errors follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common HTTP Status Codes

| Status | Meaning |
|--------|---------|
| 200 | Request succeeded |
| 202 | Request accepted (processing) |
| 400 | Bad request / Invalid input |
| 404 | Resource not found |
| 500 | Server error |

---

## Data Types

### Document ID
UUID string format: `550e8400-e29b-41d4-a716-446655440000`

### Session ID
Any string, typically: `session-001`, `user-001-chat-123`, etc.

### Chunk ID
Non-negative integer: 0, 1, 2, ...

### Token Usage
Token counts are character-based approximations:
- Prompt tokens: ~1 token per 4 characters
- Candidate tokens: ~1 token per 4 characters

---

## Rate Limiting

The system is limited by:
1. **Gemini API Rate Limits**: Default Google Gemini API quotas
2. **Server Resources**: CPU and memory of the host machine
3. **File Size**: Practical document size limits based on memory

---

## Best Practices

1. **Reuse Session IDs**: For multi-turn conversations
2. **Handle Status 202**: Poll status endpoint when waiting for processing
3. **Error Handling**: Always check response status codes
4. **Token Optimization**: Monitor token usage per session
5. **Batch Queries**: Ask multiple questions per session to optimize costs

---

## Example Workflow

```bash
# 1. Check API is running
curl http://localhost:8000/health

# 2. Upload a document
UPLOAD_RESPONSE=$(curl -s -X POST http://localhost:8000/upload \
  -F "file=@document.pdf")
DOC_ID=$(echo $UPLOAD_RESPONSE | jq -r '.document_id')

# 3. Wait for processing
while true; do
  STATUS=$(curl -s http://localhost:8000/documents/$DOC_ID/status \
    | jq -r '.status')
  if [ "$STATUS" = "completed" ]; then break; fi
  sleep 2
done

# 4. Ask a question
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d "{
    \"session_id\": \"my-session\",
    \"document_ids\": [\"$DOC_ID\"],
    \"question\": \"What is the main topic?\"
  }"

# 5. View conversation
curl http://localhost:8000/session/my-session

# 6. Export as PDF
curl http://localhost:8000/session/my-session/export \
  -o transcript.pdf
```

---

## Interactive API Exploration

Visit the interactive Swagger UI at:
```
http://localhost:8000/docs
```

Or ReDoc at:
```
http://localhost:8000/redoc
```

These provide interactive documentation where you can test endpoints directly.
