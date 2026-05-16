"""
query.py
=========
Responsible for retrieval and LLM generation.

Flow:
  1. Load the pre-built Chroma DB from disk
  2. Embed the user's query using the same HuggingFace model
  3. Retrieve the top 5 most similar chunks (k=5)
  4. Build a clinical prompt with the retrieved context
  5. Send to Groq (llama-3.3-70b-versatile) and return the answer

Usage:
  python query.py
  (or import generate_basic_rag_report() into your FastAPI server)
"""

import os
import time
from dotenv import load_dotenv
from groq import Groq
from vector_store import load_vector_store

# ── Load environment variables ──────────────────────────────────────────────────
# Looks for .env in config/ folder (two levels up from src/basic_rag/)
ENV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "config", ".env")
load_dotenv(ENV_PATH)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL   = "llama-3.3-70b-versatile"

# ── Top K chunks to retrieve ─────────────────────────────────────────────────
TOP_K = 5

# ── System prompt for the clinical AI ────────────────────────────────────────
SYSTEM_PROMPT = """You are a highly accurate clinical AI assistant.
Your job is to answer the user's medical question using ONLY the context provided below.
The context is retrieved from a real healthcare database containing patient records,
drug interactions, nursing care plans, and symptom/precaution data.

Rules:
- Use ONLY the provided context. Do not hallucinate or make up information.
- If the answer is not in the context, clearly say: "I could not find enough information in the provided records."
- Structure your answer clearly with sections where applicable.
- Be concise but thorough.
"""


def extract_patient_id_from_query(query: str) -> str:
    """Use Groq to extract a 7 or 8 digit patient ID from the query."""
    client = Groq(api_key=GROQ_API_KEY)
    extraction_prompt = f"""
    You are a data extractor. Look at the following user query and extract any 7 or 8 digit patient ID.
    If you find one, return ONLY the digits.
    If you do not find one, return the exact string "NONE".
    
    Query: "{query}"
    """
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": extraction_prompt}],
        model="llama-3.3-70b-versatile",
        temperature=0,
        max_tokens=10,
    )
    result = response.choices[0].message.content.strip()
    return result if result != "NONE" and result.isdigit() else None


def retrieve_context(query: str) -> tuple[str, list, str]:
    """
    Load Chroma DB and retrieve the top 5 most relevant chunks.
    Uses LLM-powered Hybrid Search if a patient ID is found in the query.
    """
    # ── HYBRID SEARCH UPGRADE ──────────────────────────────────────────────────
    patient_id = extract_patient_id_from_query(query)
    
    vector_store = load_vector_store()
    
    if patient_id:
        print(f"  [Hybrid Search] Extracted Patient ID: {patient_id}. Applying filter...")
        # Tell ChromaDB to ONLY look at chunks with this exact metadata
        retriever = vector_store.as_retriever(
            search_kwargs={"k": TOP_K, "filter": {"patient_nbr": patient_id}}
        )
    else:
        # Standard vector search
        retriever = vector_store.as_retriever(search_kwargs={"k": TOP_K})
        
    chunks = retriever.invoke(query)

    # Format the chunks into a readable context block
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        source = chunk.metadata.get("source", "Unknown")
        content = chunk.page_content.strip()
        context_parts.append(f"[Chunk {i} | Source: {os.path.basename(source)}]\n{content}")

    context_text = "\n\n---\n\n".join(context_parts)
    return context_text, chunks, patient_id


def generate_basic_rag_report(query: str) -> dict:
    """
    Full Basic RAG pipeline: retrieve context + generate answer via Groq.

    Args:
        query: The user's natural language medical question.

    Returns:
        A dictionary with:
          - response: The LLM's answer
          - metrics: promptTokens, completionTokens, totalTokens, responseTime
          - retrieved_chunks: Number of chunks retrieved
    """
    start_time = time.time()

    # ── Step 1: Retrieve top 5 chunks from Chroma ───────────────────────────────
    print(f"\n  [Basic RAG] Retrieving top {TOP_K} chunks for query: '{query[:60]}...'")
    context_text, chunks, extracted_id = retrieve_context(query)
    print(f"  [Basic RAG] Retrieved {len(chunks)} chunks.")

    # ── Step 2: Build the prompt ────────────────────────────────────────────────
    full_prompt = f"""RETRIEVED CONTEXT FROM HEALTHCARE DATABASE:
{context_text}

USER QUESTION:
{query}

ANSWER:"""

    # ── Step 3: Call Groq (llama-3.3-70b-versatile) ─────────────────────────────
    client = Groq(api_key=GROQ_API_KEY)
    chat_completion = client.chat.completions.create(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": full_prompt},
        ],
        model=GROQ_MODEL,
    )

    response_time = round(time.time() - start_time, 2)

    # ── Step 4: Extract usage metrics ───────────────────────────────────────────
    usage = chat_completion.usage
    response_text = chat_completion.choices[0].message.content

    return {
        "response": response_text,
        "metrics": {
            "promptTokens":      usage.prompt_tokens,
            "completionTokens":  usage.completion_tokens,
            "totalTokens":       usage.total_tokens,
            "responseTime":      response_time,
        },
        "retrieved_chunks": len(chunks),
    }


# ── Interactive CLI for quick testing ──────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Basic RAG — Interactive Query Mode")
    print("  Type 'exit' to quit.")
    print("=" * 60)

    while True:
        user_query = input("\nAsk a medical question: ").strip()
        if user_query.lower() in ["exit", "quit"]:
            print("Exiting. Goodbye!")
            break
        if not user_query:
            continue

        result = generate_basic_rag_report(user_query)

        print("\n" + "=" * 60)
        print("ANSWER:")
        print(result["response"])
        print("\nMETRICS:")
        print(f"  Prompt Tokens     : {result['metrics']['promptTokens']}")
        print(f"  Completion Tokens : {result['metrics']['completionTokens']}")
        print(f"  Total Tokens      : {result['metrics']['totalTokens']}")
        print(f"  Response Time     : {result['metrics']['responseTime']}s")
        print(f"  Chunks Retrieved  : {result['retrieved_chunks']}")
        print("=" * 60)
