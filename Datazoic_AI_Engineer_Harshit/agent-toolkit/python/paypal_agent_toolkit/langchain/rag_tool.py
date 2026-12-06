"""Defines the rag tool behavior for the python/paypal_agent_toolkit/langchain/rag_tool.py module."""

import os
from pathlib import Path

import faiss
import numpy as np

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from langchain_groq import ChatGroq
from langchain_core.tools import tool




PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / "examples" / "langchain" / ".env"

load_dotenv(dotenv_path=ENV_PATH)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env")




llm = ChatGroq(
    temperature=0,
    model="openai/gpt-oss-120b",
)




DOC_PATH = (
    Path(__file__).parent
    / "knowledge_base"
    / "paypal_docs.txt"
)

if not DOC_PATH.exists():
    raise FileNotFoundError(f"File not found: {DOC_PATH}")

with open(DOC_PATH, "r", encoding="utf-8") as file:
    document_text = file.read()




def split_documents(text):
    return [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]


documents = split_documents(document_text)

print("Total document chunks:", len(documents))




print("Loading embedding model...")

embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

print("Embedding model loaded successfully.")




embeddings = embedding_model.encode(
    documents,
    convert_to_numpy=True,
    normalize_embeddings=True
)

embeddings = np.asarray(embeddings, dtype=np.float32)




dimension = embeddings.shape[1]

vector_database = faiss.IndexFlatIP(dimension)
vector_database.add(embeddings)

print("FAISS database created successfully.")
print("Total indexed documents:", vector_database.ntotal)




def retrieve_documents(query, top_k=3):

    query_embedding = embedding_model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    query_embedding = np.asarray(
        query_embedding,
        dtype=np.float32
    )

    scores, indices = vector_database.search(
        query_embedding,
        min(top_k, len(documents))
    )

    results = []

    for score, index in zip(scores[0], indices[0]):

        if index == -1:
            continue

        results.append({
            "content": documents[index],
            "score": float(score)
        })

    return results




def ask_paypal_knowledge_base(query):

    results = retrieve_documents(query, top_k=3)

    if not results:
        return "No relevant documentation was found."

    context = "\n\n".join(
        result["content"]
        for result in results
    )

    prompt = f"""
You are a PayPal documentation assistant.

Answer the question using only the supplied context.

Do not invent information.
If the answer is not available in the context,
clearly state that it is not available.

Documentation:
{context}

Question:
{query}

Answer:
"""

    response = llm.invoke(prompt)

    answer = response.content

    sources = "\n\nRetrieved document relevance scores:\n"

    for result in results:
        sources += f"- Score: {result['score']:.3f}\n"

    return str(answer) + sources




@tool
def search_paypal_knowledge_base(query: str) -> str:
    """
    Retrieve PayPal documentation and generate
    answers using Groq and FAISS.
    """

    return ask_paypal_knowledge_base(query)




if __name__ == "__main__":

    print("\n===== PAYPAL RAG KNOWLEDGE BASE =====")

    while True:

        question = input(
            "\nAsk a question about PayPal (or type exit): "
        ).strip()

        if question.lower() == "exit":
            break

        if not question:
            continue

        try:

            result = search_paypal_knowledge_base.invoke({
                "query": question
            })

            print("\n===== RAG GENERATED ANSWER =====")
            print(result)

        except Exception as error:
            print("\nRAG Error:", str(error))
