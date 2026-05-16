"""
pipeline.py
============
The main orchestrator script. Run this ONCE to build the Chroma DB.

It imports and runs the modular components in order:
  1. data_loaders.py  → Load all raw files
  2. chunker.py       → Split into 1000-char chunks
  3. embedder.py      → (initialized inside vector_store.py)
  4. vector_store.py  → Embed and save to Chroma DB

Usage:
  python pipeline.py
"""

import time
from data_loaders import load_all_documents
from chunker import chunk_documents
from vector_store import build_and_save_vector_store


def run_pipeline():
    print("=" * 60)
    print("  Basic RAG — Ingestion Pipeline")
    print("=" * 60)

    start_time = time.time()

    # ── Step 1: Load all raw files ──────────────────────────────────────────────
    documents = load_all_documents()
    if not documents:
        print("\n[ERROR] No documents were loaded. Check your data/raw/ folder.")
        return

    # ── Step 2: Chunk all documents ─────────────────────────────────────────────
    chunks = chunk_documents(documents)
    if not chunks:
        print("\n[ERROR] No chunks were created. Check the chunker settings.")
        return

    # ── Steps 3 & 4: Embed and store in Chroma DB ──────────────────────────────
    vector_store = build_and_save_vector_store(chunks)

    elapsed = round(time.time() - start_time, 2)

    print("\n" + "=" * 60)
    print("  Pipeline Complete!")
    print(f"  Total time taken : {elapsed} seconds")
    print(f"  Total chunks stored: {len(chunks)}")
    print("  You can now run query.py to start asking questions!")
    print("=" * 60)


if __name__ == "__main__":
    run_pipeline()
