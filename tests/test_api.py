import io

import psycopg
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from doc_chat.main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def fake_claude(monkeypatch):
    async def fake_stream(req, chunks):
        yield "Hello "
        yield "Dileep"

    monkeypatch.setattr("doc_chat.main.stream_reply", fake_stream)
    monkeypatch.setattr("doc_chat.main.search", lambda question: [])

@pytest.fixture(autouse=True)
def saved(monkeypatch):
    # Collects what would be saved, so tests never write to the real database
    calls = []

    def fake_save(name, text):
        calls.append((name, text))
        return {"id": 1, "chunks": 1}

    monkeypatch.setattr("doc_chat.main.save_document", fake_save)
    return calls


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

def test_rejects_missing_message():
    res = client.post("/chat", json={"history": []})
    assert res.status_code == 422

def test_accepts_longest_message_and_history():
    res = client.post("/chat", json={
        "message": "x" * 4000,
        "history": [{"role": "user", "content": "Hi"}] * 50,
    })
    assert res.status_code == 200

@pytest.mark.parametrize("content", ["", "x" * 10001])
def test_rejects_bad_history_content(content):
    res = client.post("/chat", json={
        "message": "Hi",
        "history": [{"role": "user", "content": content}],
    })
    assert res.status_code == 422

def test_chat_answers_from_chunks_found_for_the_message(monkeypatch):
    async def show_chunks(req, chunks):
        yield chunks[0]["content"]

    monkeypatch.setattr("doc_chat.main.stream_reply", show_chunks)
    monkeypatch.setattr("doc_chat.main.search", lambda question: [{"content": f"Found for: {question}"}])
    res = client.post("/chat", json={"message": "Refunds?"})
    assert res.text == "Found for: Refunds?"

def test_chat_reports_database_down(monkeypatch):
    def broken_search(question):
        raise psycopg.OperationalError("connection to 10.0.0.5 refused")

    monkeypatch.setattr("doc_chat.main.search", broken_search)
    res = client.post("/chat", json={"message": "Hello"})
    assert res.status_code == 503
    # A fixed message, so database details don't reach the user
    assert res.json() == {"detail": "Could not search the documents. Try again later."}

def test_upload_saves_text(saved):
    res = client.post("/documents", files={"file": ("notes.txt", b"Refunds within 30 days.")})
    assert res.status_code == 200
    assert res.json() == {"id": 1, "chunks": 1}
    assert saved == [("notes.txt", "Refunds within 30 days.")]

@pytest.mark.parametrize("name, data", [
    ("photo.txt", b"\xff\xfe\x00"),  # not valid UTF-8 text
    ("broken.pdf", b"this is not a pdf"),
])
def test_upload_rejects_unreadable_file(saved, name, data):
    res = client.post("/documents", files={"file": (name, data)})
    assert res.status_code == 400
    assert res.json()["detail"] == "Could not read this file"
    assert saved == []

def test_upload_rejects_blank_text(saved):
    res = client.post("/documents", files={"file": ("empty.txt", b" \n ")})
    assert res.status_code == 400
    assert res.json()["detail"] == "No text found in this file"
    assert saved == []

def test_upload_rejects_pdf_without_text(saved):
    # A blank page stands in for a scanned PDF with no text layer
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    pdf = io.BytesIO()
    writer.write(pdf)

    res = client.post("/documents", files={"file": ("scan.pdf", pdf.getvalue())})
    assert res.status_code == 400
    assert res.json()["detail"] == "No text found in this file"
    assert saved == []

def test_upload_rejects_missing_file():
    res = client.post("/documents")
    assert res.status_code == 422
