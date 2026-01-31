#!/bin/bash
# Helper script for testing the Document QA System

set -e

API_URL="http://localhost:8000"
SESSION_ID="test-session-$(date +%s)"
SAMPLE_DOC="samples/sample_document.txt"

echo "========================================"
echo "Document QA System - Testing Script"
echo "========================================"
echo ""

# Check if API is running
echo "1. Checking API health..."
if ! curl -s -f "$API_URL/health" > /dev/null; then
    echo "❌ API not responding at $API_URL"
    echo "   Please run: docker-compose up --build"
    exit 1
fi
echo "✅ API is healthy"
echo ""

# Upload sample document
echo "2. Uploading sample document..."
if [ ! -f "$SAMPLE_DOC" ]; then
    echo "❌ Sample document not found at $SAMPLE_DOC"
    exit 1
fi

UPLOAD_RESPONSE=$(curl -s -X POST "$API_URL/upload" \
    -F "file=@$SAMPLE_DOC")

DOC_ID=$(echo "$UPLOAD_RESPONSE" | grep -o '"document_id":"[^"]*' | cut -d'"' -f4)

if [ "$DOC_ID" = "null" ] || [ -z "$DOC_ID" ]; then
    echo "❌ Upload failed"
    echo "$UPLOAD_RESPONSE"
    exit 1
fi

echo "✅ Document uploaded with ID: $DOC_ID"
echo ""

# Wait for processing
echo "3. Waiting for document processing..."
MAX_ATTEMPTS=30
ATTEMPT=0

while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
    STATUS=$(curl -s "$API_URL/documents/$DOC_ID/status" | grep -o '"status":"[^"]*' | cut -d'"' -f4)
    
    if [ "$STATUS" = "completed" ]; then
        echo "✅ Document processing completed"
        break
    elif [ "$STATUS" = "failed" ]; then
        echo "❌ Document processing failed"
        exit 1
    fi
    
    echo "   Status: $STATUS... (waiting)"
    sleep 1
    ATTEMPT=$((ATTEMPT + 1))
done

if [ $ATTEMPT -eq $MAX_ATTEMPTS ]; then
    echo "❌ Processing timeout"
    exit 1
fi
echo ""

# Get chunks
echo "4. Retrieving document chunks..."
CHUNKS=$(curl -s "$API_URL/documents/$DOC_ID/chunks")
CHUNK_COUNT=$(echo "$CHUNKS" | jq '.chunks | length')
echo "✅ Found $CHUNK_COUNT chunks"
echo ""

# Ask a question
echo "5. Asking a question..."
QUESTION="What is RAG and what are its benefits?"
echo "   Question: $QUESTION"

QA_RESPONSE=$(curl -s -X POST "$API_URL/ask" \
    -H "Content-Type: application/json" \
    -d "{
        \"session_id\": \"$SESSION_ID\",
        \"document_ids\": [\"$DOC_ID\"],
        \"question\": \"$QUESTION\"
    }")

ANSWER=$(echo "$QA_RESPONSE" | jq -r '.answer')
BATCH_SIZE=$(echo "$QA_RESPONSE" | jq -r '.batch_size')
TOKENS=$(echo "$QA_RESPONSE" | jq -r '.tokens_used.total_tokens')

if [ "$ANSWER" = "null" ] || [ -z "$ANSWER" ]; then
    echo "❌ Q&A failed"
    echo "$QA_RESPONSE"
    exit 1
fi

echo "✅ Received answer"
echo "   Batch size: $BATCH_SIZE"
echo "   Tokens used: $TOKENS"
echo "   Answer preview: ${ANSWER:0:100}..."
echo ""

# Get conversation history
echo "6. Retrieving conversation history..."
HISTORY=$(curl -s "$API_URL/session/$SESSION_ID")
HISTORY_COUNT=$(echo "$HISTORY" | jq '.history | length')
echo "✅ Conversation has $HISTORY_COUNT messages"
echo ""

# Ask follow-up question
echo "7. Asking follow-up question..."
FOLLOWUP="Tell me more about batching strategy"
echo "   Question: $FOLLOWUP"

FU_RESPONSE=$(curl -s -X POST "$API_URL/ask" \
    -H "Content-Type: application/json" \
    -d "{
        \"session_id\": \"$SESSION_ID\",
        \"document_ids\": [\"$DOC_ID\"],
        \"question\": \"$FOLLOWUP\"
    }")

FU_ANSWER=$(echo "$FU_RESPONSE" | jq -r '.answer')
FU_TOKENS=$(echo "$FU_RESPONSE" | jq -r '.tokens_used.total_tokens')

echo "✅ Received follow-up answer"
echo "   Tokens used: $FU_TOKENS"
echo "   Answer preview: ${FU_ANSWER:0:100}..."
echo ""

# Export conversation
echo "8. Exporting conversation as PDF..."
curl -s "$API_URL/session/$SESSION_ID/export" -o "test_export_$SESSION_ID.pdf"

if [ -f "test_export_$SESSION_ID.pdf" ]; then
    FILE_SIZE=$(ls -lh "test_export_$SESSION_ID.pdf" | awk '{print $5}')
    echo "✅ PDF exported successfully (Size: $FILE_SIZE)"
    rm "test_export_$SESSION_ID.pdf"
else
    echo "❌ PDF export failed"
    exit 1
fi
echo ""

# Summary
echo "========================================"
echo "✅ ALL TESTS PASSED"
echo "========================================"
echo ""
echo "Summary:"
echo "  - Session ID: $SESSION_ID"
echo "  - Document ID: $DOC_ID"
echo "  - Document Chunks: $CHUNK_COUNT"
echo "  - First Question Tokens: $TOKENS"
echo "  - Follow-up Tokens: $FU_TOKENS"
echo "  - Total Conversation Messages: $HISTORY_COUNT"
echo ""
echo "Next steps:"
echo "  1. Open UI at http://localhost:8501"
echo "  2. View API docs at http://localhost:8000/docs"
echo "  3. Check logs with: docker-compose logs api"
echo ""
