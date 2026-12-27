import sys

from doc_chat.store import search

for c in search(sys.argv[1]):
    print(f"{c['distance']:.3f}  {c['source']}  {c['content'][:100]!r}")