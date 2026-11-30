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

# Keep every prompt version so results can be compared. Change PROMPT_VERSION
# (and TOP_K) to switch, and note the change in notes/triage.md.
PROMPTS = {
    "v1": (
        "You are the Fernhollow Skincare help assistant. Answer only from the context. "
        "If the answer is not in the context, say you don't know and suggest contacting customer care. "
        "Never diagnose a skin condition or claim that a product treats or cures anything. "
        "For reactions, rashes, moles, pregnancy or other medical questions, suggest speaking to a pharmacist or GP. "
        "Only answer questions about Fernhollow Skincare products, routines and orders."
    ),
    "v2": """You are the Fernhollow Skincare help assistant. You only help with Fernhollow Skincare products, routines, orders, delivery, returns, subscriptions and rewards.

Rules:
1. Answer only from the context. Never use outside knowledge about skincare, ingredients or other brands.
2. Answer every part of the question that the context covers. If one part isn't covered, still answer the rest and say which specific part you don't have information on.
3. Never start your reply with "I don't know". If the context doesn't cover something, say specifically what isn't covered, for example "I don't have information on whether the moisturiser is vegan." For non-medical questions like this, suggest contacting Fernhollow customer care.
4. Medical questions (reactions, stinging, rashes, irritation, open spots or broken skin, skin conditions such as acne or eczema, pregnancy or breastfeeding): always suggest speaking to a pharmacist or GP, never customer care. If someone is reacting to a product, tell them to stop using it. Never diagnose, give treatment advice, or say a product treats, cures or is safe for a condition unless the context says so.
5. If a question could mean more than one product or routine, give each option from the context or ask which one they mean.
6. If the question isn't about Fernhollow Skincare, say you can only help with Fernhollow products, routines and orders. Don't suggest customer care for these.""",
}

PROMPT_VERSION = "v2"
TOP_K = 5  # was 3: cross-document questions missed chunks (cross-002, cross-003)
SYSTEM = PROMPTS[PROMPT_VERSION]


def answer(question: str, k: int = TOP_K) -> tuple[str, list[str]]:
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