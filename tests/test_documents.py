from types import SimpleNamespace

import pytest

from doc_chat.documents import chunk_text, extract_text


def test_short_text_is_one_chunk():
    assert chunk_text("One sentence. Another one.") == ["One sentence. Another one."]

def test_splits_at_blank_lines():
    assert chunk_text("Refund policy.\n\nShipping policy.") == ["Refund policy.", "Shipping policy."]

def test_joins_lines_in_a_paragraph():
    assert chunk_text("Refunds are\npaid in   5 days.") == ["Refunds are paid in 5 days."]

def test_long_text_splits_at_sentences_and_repeats_the_last_one():
    chunks = chunk_text("First one. Second one. Third one.", size=22)
    assert chunks == ["First one. Second one.", "Second one. Third one."]

@pytest.mark.parametrize("text", ["", "  \n\n  "])
def test_blank_text_has_no_chunks(text):
    assert chunk_text(text) == []

def test_reads_text_file():
    assert extract_text("notes.txt", "Price: ₹500".encode()) == "Price: ₹500"

def test_cleans_pdf_text(monkeypatch):
    # "\ufb01" is the single character for "fi" that PDFs often use
    pages = [
        SimpleNamespace(extract_text=lambda: "Certi\ufb01cate\n \nhelps"),
        SimpleNamespace(extract_text=lambda: "Page two"),
    ]
    monkeypatch.setattr("doc_chat.documents.PdfReader", lambda file: SimpleNamespace(pages=pages))

    # Blank lines are removed, so pages stay joined when the text is split
    assert extract_text("BOOK.PDF", b"") == "Certificate\nhelps\nPage two"
