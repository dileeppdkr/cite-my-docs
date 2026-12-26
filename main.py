from typing import Literal

from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

load_dotenv()
app = FastAPI()
client = AsyncAnthropic() # read ANTHROPIC_API_KEY from environment variable

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000, description="The message to send to the model.")
    history: list[Message] = []  # Optional conversation history, can be empty

async def stream_reply(req: ChatRequest):
    # Combine the new message with the conversation history
    messages = req.history + [{"role": "user", "content": req.message}]

    async with client.messages.stream(
        model="claude-haiku-5-5",
        messages=messages,
        max_tokens=1024
    ) as stream:
        async for text in stream.text_stream:
            yield text

@app.post("/chat")
async def chat(request: ChatRequest):
    return StreamingResponse(stream_reply(request), media_type="text/plain")