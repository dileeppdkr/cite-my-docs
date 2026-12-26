import sys

from dotenv import load_dotenv

from rag import search

load_dotenv()
for c in search(sys.argv[1]):
    print(f"{c['distance']:.3f}  {c['source']}  {c['content'][:100]!r}")