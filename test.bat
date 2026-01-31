@echo off
REM Helper script for testing the Document QA System on Windows

setlocal enabledelayedexpansion

set API_URL=http://localhost:8000
set SAMPLE_DOC=samples\sample_document.txt

echo.
echo ========================================
echo Document QA System - Testing Script
echo ========================================
echo.

REM Check if curl is available
where curl >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: curl not found. Please ensure curl is installed.
    exit /b 1
)

REM Check API health
echo 1. Checking API health...
curl -s -f "%API_URL%/health" >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo X API not responding at %API_URL%
    echo   Please run: docker-compose up --build
    exit /b 1
)
echo + API is healthy
echo.

REM Check sample document exists
if not exist "%SAMPLE_DOC%" (
    echo X Sample document not found at %SAMPLE_DOC%
    exit /b 1
)

REM Upload document
echo 2. Uploading sample document...
for /f "tokens=*" %%A in ('powershell -Command "iex (curl -s -X POST "%API_URL%/upload" -F '@file=%SAMPLE_DOC%') | findstr document_id"') do (
    set UPLOAD_RESPONSE=%%A
)

echo + Document upload initiated
echo.

REM Create temporary file for responses
set TEMP_FILE=%TEMP%\qa_test_%RANDOM%.json

REM Upload and get document ID
echo 2. Uploading sample document...
curl -s -X POST "%API_URL%/upload" -F "file=@%SAMPLE_DOC%" > "%TEMP_FILE%"

REM Extract document ID using powershell
for /f "tokens=*" %%A in ('powershell -Command "(Get-Content %TEMP_FILE% | ConvertFrom-Json).document_id"') do (
    set DOC_ID=%%A
)

if "!DOC_ID!"=="" (
    echo X Upload failed
    echo   Check that the API is running
    del "%TEMP_FILE%" 2>nul
    exit /b 1
)

echo + Document uploaded with ID: !DOC_ID!
echo.

REM Wait for processing
echo 3. Waiting for document processing...
set ATTEMPT=0
set MAX_ATTEMPTS=30

:wait_loop
if !ATTEMPT! GEQ !MAX_ATTEMPTS! (
    echo X Processing timeout
    del "%TEMP_FILE%" 2>nul
    exit /b 1
)

curl -s "%API_URL%/documents/!DOC_ID!/status" > "%TEMP_FILE%"
for /f "tokens=*" %%A in ('powershell -Command "(Get-Content %TEMP_FILE% | ConvertFrom-Json).status"') do (
    set STATUS=%%A
)

if "!STATUS!"=="completed" (
    echo + Document processing completed
    goto :chunks_step
) else if "!STATUS!"=="failed" (
    echo X Document processing failed
    del "%TEMP_FILE%" 2>nul
    exit /b 1
) else (
    echo   Status: !STATUS%!... (waiting)
    timeout /t 1 /nobreak > nul
    set /a ATTEMPT=!ATTEMPT! + 1
    goto :wait_loop
)

:chunks_step
echo.

REM Get chunks
echo 4. Retrieving document chunks...
curl -s "%API_URL%/documents/!DOC_ID!/chunks" > "%TEMP_FILE%"
for /f "tokens=*" %%A in ('powershell -Command "(Get-Content %TEMP_FILE% | ConvertFrom-Json).chunks | Measure-Object | Select -ExpandProperty Count"') do (
    set CHUNK_COUNT=%%A
)

echo + Found !CHUNK_COUNT! chunks
echo.

REM Ask a question
echo 5. Asking a question...
set QUESTION=What is RAG and what are its benefits?
echo    Question: !QUESTION!

set SESSION_ID=test-session-%RANDOM%
curl -s -X POST "%API_URL%/ask" ^
    -H "Content-Type: application/json" ^
    -d "{\"session_id\": \"!SESSION_ID!\", \"document_ids\": [\"!DOC_ID!\"], \"question\": \"!QUESTION!\"}" > "%TEMP_FILE%"

for /f "tokens=*" %%A in ('powershell -Command "(Get-Content %TEMP_FILE% | ConvertFrom-Json).tokens_used.total_tokens"') do (
    set TOKENS=%%A
)

for /f "tokens=*" %%A in ('powershell -Command "(Get-Content %TEMP_FILE% | ConvertFrom-Json).batch_size"') do (
    set BATCH_SIZE=%%A
)

if "!TOKENS!"=="" (
    echo X Q&A failed
    type "%TEMP_FILE%"
    del "%TEMP_FILE%" 2>nul
    exit /b 1
)

echo + Received answer
echo    Batch size: !BATCH_SIZE!
echo    Tokens used: !TOKENS!
echo.

REM Get conversation history
echo 6. Retrieving conversation history...
curl -s "%API_URL%/session/!SESSION_ID!" > "%TEMP_FILE%"
for /f "tokens=*" %%A in ('powershell -Command "(Get-Content %TEMP_FILE% | ConvertFrom-Json).history | Measure-Object | Select -ExpandProperty Count"') do (
    set HISTORY_COUNT=%%A
)

echo + Conversation has !HISTORY_COUNT! messages
echo.

REM Test PDF export
echo 7. Exporting conversation as PDF...
curl -s "%API_URL%/session/!SESSION_ID!/export" -o "test_export_!SESSION_ID!.pdf"

if exist "test_export_!SESSION_ID!.pdf" (
    echo + PDF exported successfully
    del "test_export_!SESSION_ID!.pdf"
) else (
    echo X PDF export failed
    del "%TEMP_FILE%" 2>nul
    exit /b 1
)
echo.

REM Summary
echo ========================================
echo + ALL TESTS PASSED
echo ========================================
echo.
echo Summary:
echo   - Session ID: !SESSION_ID!
echo   - Document ID: !DOC_ID!
echo   - Document Chunks: !CHUNK_COUNT!
echo   - Tokens Used: !TOKENS!
echo   - Total Conversation Messages: !HISTORY_COUNT!
echo.
echo Next steps:
echo   1. Open UI at http://localhost:8501
echo   2. View API docs at http://localhost:8000/docs
echo.

REM Cleanup
del "%TEMP_FILE%" 2>nul

endlocal
