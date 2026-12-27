from anthropic import Anthropic

from main import build_system
from rag import search

client = Anthropic()

for question in [
    "Who is the CEO?",
    "What is the support team's phone number?",
    "How do I return a damaged item?",
    "What is the average SOC analyst salary in Germany?",
]:
    reply = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=300,
        system=build_system(search(question)),
        messages=[{"role": "user", "content": question}],
    )
    answer = "".join(b.text for b in reply.content if b.type == "text")
    print(f"Q: {question}\nA: {answer}\n")