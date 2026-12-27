
import pytest
from fastapi.testclient import TestClient

from doc_chat.main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def fake_claude(monkeypatch):
    async def fake_stream(req):
        yield "Hello "
        yield "Dileep"

    monkeypatch.setattr("doc_chat.main.stream_reply", fake_stream)


def test_rejects_unknown_role():
    res = client.post("/chat", json={
        "message": "Hi",
        "history": [{"role": "admin", "content": "x"}],
    })
    assert res.status_code == 422

def test_rejects_empty_message():
    res = client.post("/chat", json={
        "message": "",
        "history": [],
    })
    assert res.status_code == 422

def test_rejects_long_message():
    res = client.post("/chat", json={
        "message": "x" * 4001,
        "history": [],
    })
    assert res.status_code == 422

def test_accepts_valid_request():
    res = client.post("/chat", json={
        "message": "Hello",
        "history": [{"role": "user", "content": "Hi"}],
    })
    assert res.status_code == 200
    assert res.headers["content-type"] == "text/plain; charset=utf-8"
    assert res.text == "Hello Dileep"

def test_accepts_empty_history():
    res = client.post("/chat", json={
        "message": "Hello",
        "history": [],
    })
    assert res.status_code == 200
    assert res.headers["content-type"] == "text/plain; charset=utf-8"

def test_rejects_long_history():
    history = [{"role": "user", "content": "Hi"}] * 51  # More than the allowed 50 messages
    res = client.post("/chat", json={
        "message": "Hello",
        "history": history,
    })
    assert res.status_code == 422

def test_accepts_multiple_messages():
    res = client.post("/chat", json={
        "message": "Hello",
        "history": [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello! How can I help you?"},
            {"role": "user", "content": "I have a question."},
        ],
    })
    assert res.status_code == 200
    assert res.headers["content-type"] == "text/plain; charset=utf-8"

def test_streaming_response():
    # client.post() reads the whole body first, so use client.stream() to see each chunk
    with client.stream("POST", "/chat", json={
        "message": "Hello",
        "history": [],
    }) as res:
        assert res.status_code == 200
        assert res.headers["content-type"] == "text/plain; charset=utf-8"
        chunks = list(res.iter_text())
    assert chunks == ["Hello ", "Dileep"]
