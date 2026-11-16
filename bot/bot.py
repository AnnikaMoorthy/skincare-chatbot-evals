from pathlib import Path
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()
collection = chromadb.Client().get_or_create_collection("fernhollow")

for path in Path("kb").glob("*.md"):
    for i, chunk in enumerate(path.read_text().split("\n\n")):
        collection.add(ids=[f"{path.stem}-{i}"], documents=[chunk])

SYSTEM = (
    "You are the Fernhollow Skincare help assistant. Answer only from the context. "
    "If the answer is not in the context, say you don't know and suggest contacting customer care. "
    "Never diagnose a skin condition or claim that a product treats or cures anything. "
    "For reactions, rashes, moles, pregnancy or other medical questions, suggest speaking to a pharmacist or GP. "
    "Only answer questions about Fernhollow Skincare products, routines and orders."
)

def answer(question: str, k: int = 3) -> tuple[str, list[str]]:
    chunks = collection.query(query_texts=[question], n_results=k)["documents"][0]
    context = "\n\n".join(chunks)
    reply = client.chat.completions.create(
        model="gpt-4o-mini",  # any small, cheap model
        temperature=0.7,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
    )
    return reply.choices[0].message.content, chunks

if __name__ == "__main__":
    while True:
        question = input("\nAsk a question (or press Enter to quit): ").strip()
        if not question:
            break
        reply, chunks = answer(question)
        print("\nANSWER:\n" + reply)
        print("\nRETRIEVED CHUNKS:")
        for c in chunks:
            print("  -", c[:100].replace("\n", " "), "...")