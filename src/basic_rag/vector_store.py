"""
vector_store.py
================
Responsible for creating, saving, and loading the Chroma vector database.

The Chroma DB is persisted to a local folder (chroma_db/) so it only needs
to be built once by running pipeline.py. After that, query.py loads it instantly.
"""

import os
from langchain_chroma import Chroma
from langchain_core.documents import Document
from embedder import get_embedding_model

# ── Chroma DB Configuration ─────────────────────────────────────────────────────
CHROMA_DB_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "chroma_db_v3")
COLLECTION_NAME = "healthcare_basic_rag_v3"


def build_and_save_vector_store(chunks: list[Document]) -> Chroma:
    """
    Build a Chroma vector store from the given document chunks and persist it to disk.

    Args:
        chunks: The chunked list of Langchain Documents.

    Returns:
        The persisted Chroma vector store object.
    """
    print(f"\n[STEP 4] Building Chroma vector store...")
    print(f"  Persisting to: {CHROMA_DB_DIR}")
    print(f"  Total chunks to embed: {len(chunks)}")
    print(f"  This may take a few minutes on first run...")

    embedding_model = get_embedding_model()

    # Build the vector store and automatically persist to disk
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embedding_model,
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_DB_DIR,
    )

    print(f"  Chroma DB built and saved successfully!")
    print(f"  Location: {CHROMA_DB_DIR}")
    return vector_store


def load_vector_store() -> Chroma:
    """
    Load an existing Chroma vector store from disk.

    Returns:
        The loaded Chroma vector store object ready for querying.

    Raises:
        FileNotFoundError: If the chroma_db folder doesn't exist yet.
    """
    if not os.path.exists(CHROMA_DB_DIR):
        raise FileNotFoundError(
            f"Chroma DB not found at '{CHROMA_DB_DIR}'.\n"
            f"Please run pipeline.py first to build the database."
        )

    print(f"  Loading Chroma DB from: {CHROMA_DB_DIR}")
    embedding_model = get_embedding_model()

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embedding_model,
        persist_directory=CHROMA_DB_DIR,
    )
    print(f"  Chroma DB loaded successfully!")
    return vector_store
