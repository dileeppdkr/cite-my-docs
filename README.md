# cite-my-docs
 
Ask questions about your own documents. Upload a text file or PDF, and the API answers from its contents, names the source, and says so when it can't find the answer.
 
Built with FastAPI, Postgres + pgvector, a local embedding model and Claude.
 
## How it works
 
1. **Upload:** text is extracted, split into chunks of about 800 characters at sentence ends, embedded locally (`bge-small-en-v1.5`, 384 dimensions) and stored in Postgres.
2. **Search:** the question is embedded with the same model, and the 16 closest chunks are fetched by cosine distance.
3. **Answer:** Claude gets only those excerpts, with instructions to answer from them alone. The reply is streamed.
 
## Results
 
I measured each change with small sets of questions, worded differently from the source text. A search "hit" means a passage that answers the question was among the chunks found. The test documents were two ebooks on the same subject and a short notes file.
 
### Choosing how to split text (14 questions, top 8 chunks)
 
| Version | Hits |
|---|---|
| Split at sentence ends | 13/14 |
| Added keyword search (hybrid) | 12/14 |
| Also split at every blank line and page break | 10/14 |
| **Also split at blank lines, in text files only** | **14/14** |
 
### Checking on 8 new questions
 
| Version | First set | New set | Total |
|---|---|---|---|
| Top 8 chunks | 14/14 | 4/8 | 18/22 |
| **Top 16 chunks** | 14/14 | 6/8 | **20/22** |
| Reranker, top 8 chunks | 14/14 | 6/8 | 20/22 |
 
The new set showed that 14/14 was too flattering. The reranker only tied with fetching more chunks, so I kept the simpler version.
 
### Final numbers
 
- **Search:** 24/26 hits across all three question sets. The last set of 4 was run only after the design was fixed. It first scored 3/4. The miss turned out to be a valid passage my test didn't list, which I confirmed in the source.
- **Answers:** 6/6 passed, graded by a second Claude model. I read every verdict by hand.
 
These sets are small, so treat the numbers as a guide, not a benchmark.
 
## What I learned
 
- **Hybrid search made results worse here.** Postgres's basic keyword ranking gave too much weight to common words.
- **Mixed chunks are hard to find.** A chunk covering several topics doesn't match any of them strongly.
- **Tests can be wrong too.** Some "misses" were correct passages I hadn't listed.
- **Check the data first.** PDF ligatures (such as the single character for "fi") had to be cleaned before indexing.
 
## Known limitations
 
- PDFs aren't split by heading, so a page covering several topics can be hard to find. This causes both remaining search misses.
- Text without sentence endings, such as a list of links, can form very large chunks.
- Search uses only the latest message, so follow-up questions may find the wrong text.
- The client sends the conversation history. The server doesn't store it.
- Scanned PDFs aren't supported, because there is no OCR.
- Uploading the same file twice stores it twice.
- There is no login or upload size limit, so it isn't ready for public use.
 
## Run it
 
You need [uv](https://docs.astral.sh/uv/), Docker and an Anthropic API key.
 
```bash
docker run -d --name doc-chat-db \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=doc_chat \
  -p 5434:5432 -v doc_chat_data:/var/lib/postgresql/data \
  pgvector/pgvector:pg17
 
# wait a few seconds for Postgres to start
docker exec doc-chat-db psql -U postgres -d doc_chat -c "CREATE EXTENSION vector;"
docker exec -i doc-chat-db psql -U postgres -d doc_chat < schema.sql
```
 
Create `.env`:
 
```
ANTHROPIC_API_KEY=your-key
DATABASE_URL=postgresql://postgres:postgres@localhost:5434/doc_chat
```
 
Start the server:
 
```bash
uv sync
uv run fastapi dev src/doc_chat/main.py
```
 
Upload a file and ask a question:
 
```bash
curl -F "file=@notes.txt" localhost:8000/documents
 
curl -N -X POST localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Can I get my money back after 2 weeks?"}'
```
 
## Tests and evals
 
```bash
uv run python -m pytest                                   # tests, no Claude calls or database
uv run python evals/eval_search.py                        # search score, free
uv run python evals/eval_search.py evals/eval_new.json    # second question set
uv run python evals/eval_answers.py                       # graded answers, calls Claude
```
 
The ebooks aren't included, so the eval scores can't be reproduced without them. To evaluate your own documents, replace the questions in the `evals/*.json` files.
 