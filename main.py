from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

load_dotenv()
app = FastAPI()
client = AsyncAnthropic() # read ANTHROPIC_API_KEY from environment variable

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000, description="The message to send to the model.")

async def stream_reply(message: str):
    async with client.messages.stream(
        model="claude-haiku-5-5",
        messages=[{"role": "user", "content": message}],
        max_tokens=1024
    ) as stream:
        async for text in stream.text_stream:
            yield text


@app.post("/chat")
async def chat(request: ChatRequest):
    return StreamingResponse(stream_reply(request.message), media_type="text/plain")