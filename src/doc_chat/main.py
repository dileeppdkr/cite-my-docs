import logging

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from doc_chat.chat import stream_reply
from doc_chat.documents import extract_text
from doc_chat.schemas import ChatRequest
from doc_chat.store import save_document

app = FastAPI()
logger = logging.getLogger(__name__)

@app.post("/chat")
async def chat(request: ChatRequest):
    return StreamingResponse(stream_reply(request), media_type="text/plain")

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
