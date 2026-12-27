import logging

import psycopg
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from doc_chat.chat import stream_reply
from doc_chat.documents import extract_text
from doc_chat.schemas import ChatRequest
from doc_chat.store import save_document, search

app = FastAPI()
logger = logging.getLogger(__name__)

@app.post("/chat")
async def chat(request: ChatRequest):
    # Search before streaming starts. After that the 200 status is already sent.
    try:
        chunks = await run_in_threadpool(search, request.message)
    except psycopg.Error:
        logger.exception("Search failed")
        raise HTTPException(503, "Could not search the documents. Try again later.")
    return StreamingResponse(stream_reply(request, chunks), media_type="text/plain")

@app.post("/documents")
def upload(file: UploadFile):
    name = file.filename or "untitled"
    try:
        text = extract_text(name, file.file.read())
    except Exception:
        logger.exception("Could not read %s", name)
        raise HTTPException(400, "Could not read this file")
    if not text.strip():
        raise HTTPException(400, "No text found in this file")
    return save_document(name, text)
