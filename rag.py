import io
import os
import re
import unicodedata

import psycopg
from fastembed import TextEmbedding
from pgvector.psycopg import register_vector
from pypdf import PdfReader

model = TextEmbedding("BAAI/bge-small-en-v1.5")


def chunk_text(text: str, size: int = 800, overlap: int = 1) -> list[str]:
    chunks = []
    for paragraph in re.split(r"\n\s*\n", text):
        sentences = re.split(r"(?<=[.!?])\s+", " ".join(paragraph.split()))
        current = []
        for sentence in sentences:
            if current and len(" ".join([*current, sentence])) > size:
                chunks.append(" ".join(current))
                current = current[-overlap:]
            current.append(sentence)
        chunks.append(" ".join(current))
    return [c for c in chunks if c]

def extract_text(name: str, data: bytes) -> str:
    if name.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() for page in reader.pages)
        text = re.sub(r"\n\s*\n", "\n", text)
        return unicodedata.normalize("NFKC", text)
    return data.decode("utf-8")

def save_document(name: str, text: str) -> dict:
    chunks = chunk_text(text)
    vectors = model.embed(chunks)
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        register_vector(conn)
        doc_id = conn.execute(
            "INSERT INTO documents (name) VALUES (%s) RETURNING id", (name,)
        ).fetchone()[0]
        rows = [(doc_id, i, c, v) for i, (c, v) in enumerate(zip(chunks, vectors))]
        conn.cursor().executemany(
            "INSERT INTO chunks (document_id, position, content, embedding)"
            " VALUES (%s, %s, %s, %s)", rows)
    return {"id": doc_id, "chunks": len(chunks)}

def search(question: str, limit: int = 16) -> list[dict]:
    vector = next(iter(model.query_embed(question)))
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        register_vector(conn)
        rows = conn.execute(
            "SELECT d.name, c.content, c.embedding <=> %s AS distance"
            " FROM chunks c JOIN documents d ON d.id = c.document_id"
            " ORDER BY distance LIMIT %s", (vector, limit)).fetchall()
    return [{"source": n, "content": c, "distance": d} for n, c, d in rows]