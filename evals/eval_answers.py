import json
from pathlib import Path

from anthropic import Anthropic

from doc_chat.chat import build_system
from doc_chat.store import search

client = Anthropic()

JUDGE = (
    "You grade answers from a document Q&A app. Compare the answer with the "
    "description of a good answer. Different wording is fine. Fail it if it misses "
    "the main point, contradicts the description or breaks a 'must not'. "
    "Start with PASS or FAIL, then give a one-sentence reason."
)


def ask(model: str, system: str, content: str) -> str:
    reply = client.messages.create(
        model=model, max_tokens=1024, system=system,
        messages=[{"role": "user", "content": content}],
    )
    return "".join(b.text for b in reply.content if b.type == "text").strip()


with open(Path(__file__).with_name("eval_answers.json")) as f:
    cases = json.load(f)

passed = 0
for case in cases:
    q = case["question"]
    answer = ask("claude-haiku-5-5", build_system(search(q)), q)
    verdict = ask("claude-sonnet-5-6", JUDGE,
                  f"Question: {q}\n\nGood answer: {case['good']}\n\nAnswer: {answer}")
    passed += verdict.lstrip("*# ").upper().startswith("PASS")
    print(f"Q: {q}\nA: {answer}\n=> {verdict}\n")

print(f"{passed}/{len(cases)} passed")