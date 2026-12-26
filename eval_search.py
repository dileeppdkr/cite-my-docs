import json

from dotenv import load_dotenv

from rag import search

load_dotenv()
with open("eval.json") as f:
    cases = json.load(f)

for limit in (4, 8):
    hits = 0
    for case in cases:
        chunks = search(case["question"], limit)
        text = " ".join(" ".join(c["content"] for c in chunks).split())
        if case["expect"].lower() in text.lower():
            hits += 1
        else:
            print(f"  MISS (limit {limit}): {case['question']}")
    print(f"limit {limit}: {hits}/{len(cases)} found")