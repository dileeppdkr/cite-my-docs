from fastembed import TextEmbedding

model = TextEmbedding("BAAI/bge-small-en-v1.5", device="cuda", batch_size=32)
refund, money_back, weather = model.embed([
    "How do I get a refund?",
    "I want my money back.",
    "It is raining in Bengaluru today.",
])

print("size:", len(refund))
print("refund vs money back:", refund @ money_back)
print("refund vs weather:", refund @ weather)