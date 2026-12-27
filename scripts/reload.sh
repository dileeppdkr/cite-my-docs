set -e
cd "$(dirname "$0")/.."
docker exec doc-chat-db psql -U postgres -d doc_chat -c "TRUNCATE documents CASCADE;"
for f in notes.txt *.pdf; do
  curl -sf -F "file=@$f" localhost:8000/documents
  echo
done
uv run python evals/eval_search.py