"""
embedder.py
============
Responsible for initializing the HuggingFace embedding model.

Model: all-MiniLM-L6-v2
  - Free, runs entirely locally (no API key needed)
  - Fast and lightweight — ideal for hackathon demos
  - Produces 384-dimensional dense vectors
"""

from langchain_huggingface import HuggingFaceEmbeddings

# ── Embedding Model Configuration ──────────────────────────────────────────────
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# Cache the model so it's only loaded once
_embedding_model = None


def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Initialize and return the HuggingFace embedding model.
    Uses a module-level cache so the model is only downloaded/loaded once.
    """
    global _embedding_model
    if _embedding_model is None:
        print(f"\n[STEP 3] Loading embedding model: {EMBEDDING_MODEL_NAME}...")
        _embedding_model = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL_NAME,
            model_kwargs={"device": "cpu"},   # Use CPU — works on any machine
            encode_kwargs={"normalize_embeddings": True},
        )
        print(f"  Embedding model loaded successfully.")
    return _embedding_model
