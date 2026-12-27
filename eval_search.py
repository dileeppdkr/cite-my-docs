import json

from dotenv import load_dotenv

from rag import search

load_dotenv()
with open("eval.json") as f:
    cases = json.load(f)

questions = [c["question"] for c in cases]
assert len(questions) == len(set(questions)), "Duplicate question in eval.json"

for limit in (4, 8, 16):
    hits = 0
    for case in cases:
        chunks = search(case["question"], limit)
        text = " ".join(" ".join(c["content"] for c in chunks).split())

        expected = case["expect"]
        if isinstance(expected, str):
            expected = [expected]

        if any(e.lower() in text.lower() for e in expected):
            hits += 1
        else:
            print(f"  MISS (limit {limit}): {case['question']}")
    print(f"limit {limit}: {hits}/{len(cases)} found")