# doc-chat

Upload PDF or text files, then ask questions about them. Answers stream back from Claude, use only your documents, and name the source file.

Built with FastAPI, Postgres with pgvector, and local embeddings from fastembed.

## How it works

1. `POST /documents` extracts the text from a file, splits it into 800-character chunks that overlap by 100, and stores each chunk with its embedding in Postgres.
2. `POST /chat` embeds your question, finds the 8 closest chunks, and sends them to Claude with the question.
3. Claude answers from those chunks, or says it doesn't know if the answer isn't there.

Embeddings (`BAAI/bge-small-en-v1.5`) run on your machine. The question, the chat history and the matching chunks are sent to the Anthropic API.

## Setup

You need [uv](https://docs.astral.sh/uv/), Docker and an [Anthropic API key](https://platform.claude.com/).

Install the dependencies:

```bash
uv sync
```

Start Postgres with pgvector:

```bash
docker run -d --name doc-chat-db -p 5434:5432 \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=doc_chat \
  pgvector/pgvector:pg17
```

Wait a few seconds for it to start, then create the tables:

```bash
docker exec doc-chat-db psql -U postgres -d doc_chat -c "CREATE EXTENSION IF NOT EXISTS vector"
docker exec -i doc-chat-db psql -U postgres -d doc_chat < schema.sql
```

Create a `.env` file:

```
ANTHROPIC_API_KEY=your-key
DATABASE_URL=postgresql://postgres:postgres@localhost:5434/doc_chat
```

Start the server. The first start downloads the embedding model.

```bash
uv run fastapi dev main.py
```

## Usage

Upload a file. `notes.txt` is a small sample in this repo.

```bash
curl -F "file=@notes.txt" localhost:8000/documents
```

Ask a question:

```bash
curl -N -X POST localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"message": "Can I get my money back after 2 weeks?"}'
```

To continue a conversation, send the earlier messages in `history`:

```json
{
  "message": "How long does the refund take?",
  "history": [
    {"role": "user", "content": "Can I get my money back after 2 weeks?"},
    {"role": "assistant", "content": "Yes, within 30 days of purchase."}
  ]
}
```

A message can be up to 4,000 characters, and `history` can hold up to 50 messages. Interactive API docs are at `http://localhost:8000/docs`.

## Tests and search checks

Run the API tests. They use a fake Claude reply and don't need the database.

```bash
uv run pytest
```

See which chunks a question finds, closest first:

```bash
uv run python search_demo.py "Can I get my money back after 2 weeks?"
```

Check that search finds the expected text for each question in `eval.json`:

```bash
uv run python eval_search.py
```

Two of the three questions in `eval.json` are about a PDF that isn't in this repo, so they will miss. Replace them with questions about your own files.

## Limits

- There is no login. Anyone who can reach the server can upload files and ask questions about every uploaded file.
- Scanned PDFs with no text layer are rejected.
- Uploading the same file twice stores it twice, and there is no endpoint to delete a file.
