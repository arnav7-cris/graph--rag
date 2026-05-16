"""
chunker.py
===========
Responsible for splitting large documents into smaller, manageable chunks.

Settings:
  - chunk_size: 1000 characters
  - chunk_overlap: 200 characters
  - Splitter: RecursiveCharacterTextSplitter
"""

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# ── Chunk Configuration ─────────────────────────────────────────────────────────
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def get_splitter() -> RecursiveCharacterTextSplitter:
    """Initialize and return the text splitter with configured settings."""
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        # Try splitting on paragraphs first, then sentences, then words, then chars
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def chunk_documents(documents: list[Document]) -> list[Document]:
    """
    Split a list of Langchain Documents into smaller chunks.

    Args:
        documents: The raw list of Documents from the loaders.

    Returns:
        A new, larger list of smaller Document chunks.
    """
    print("\n[STEP 2] Chunking all documents...")
    splitter = get_splitter()

    chunks = splitter.split_documents(documents)

    print(f"  Original documents : {len(documents)}")
    print(f"  Total chunks created: {len(chunks)}")
    print(f"  Chunk size          : {CHUNK_SIZE} chars")
    print(f"  Chunk overlap       : {CHUNK_OVERLAP} chars")
    return chunks
