import asyncio
from types import SimpleNamespace

import httpx
import pytest
from anthropic import APIConnectionError

from doc_chat.chat import build_messages, build_system, stream_reply
from doc_chat.schemas import ChatRequest

CHUNK = {"source": "notes.txt", "content": "Refunds within 30 days.", "distance": 0.2}


class FakeStream:
    def __init__(self, error=None):
        self.error = error

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    @property
    async def text_stream(self):
        yield "Yes, "
        if self.error:
            raise self.error
        yield "within 30 days."

@pytest.fixture
def claude(monkeypatch):
    # Stands in for Claude and records what it was sent
    fake = SimpleNamespace(stream=FakeStream(), sent={})

    def fake_call(**kwargs):
        fake.sent.update(kwargs)
        return fake.stream

    monkeypatch.setattr("doc_chat.chat.client", SimpleNamespace(messages=SimpleNamespace(stream=fake_call)))
    return fake

def read_reply(message):
    async def collect():
        return [text async for text in stream_reply(ChatRequest(message=message), [CHUNK])]

    return asyncio.run(collect())


def test_new_message_goes_after_history():
    req = ChatRequest(message="And shipping?", history=[
        {"role": "user", "content": "Refunds?"},
        {"role": "assistant", "content": "30 days."},
    ])
    assert build_messages(req) == [
        {"role": "user", "content": "Refunds?"},
        {"role": "assistant", "content": "30 days."},
        {"role": "user", "content": "And shipping?"},
    ]

def test_prompt_has_each_chunk_with_its_source():
    prompt = build_system([CHUNK, {"source": "book.pdf", "content": "SOC roles.", "distance": 0.3}])
    assert "[notes.txt]\nRefunds within 30 days." in prompt
    assert "[book.pdf]\nSOC roles." in prompt

def test_reply_is_streamed_from_the_chunks(claude):
    reply = read_reply("Can I get a refund?")
    assert reply == ["Yes, ", "within 30 days."]
    assert claude.sent["system"] == build_system([CHUNK])
    assert claude.sent["messages"] == [{"role": "user", "content": "Can I get a refund?"}]

def test_claude_error_ends_the_reply_with_a_message(claude):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    claude.stream = FakeStream(error=APIConnectionError(request=request))
    reply = read_reply("Can I get a refund?")
    assert reply[0] == "Yes, "
    assert len(reply) == 2 and reply[1].startswith("Error")
