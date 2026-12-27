import io
import re
import unicodedata

from pypdf import PdfReader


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
