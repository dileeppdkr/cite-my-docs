from typing import Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=10000, description="The content of the message.")

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000, description="The message to send to the model.")
    history: list[Message] = Field(default=[], max_length=50)
