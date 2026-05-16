"""
data_loaders.py
================
Responsible for loading all raw data files into Langchain Document objects.

Files loaded:
  - diabetic_data.csv
  - drug_interactions_openfda.csv
  - symptom_precaution.csv
  - dataset.csv
  - parsed_nursing_plan.md
"""

import os
from langchain_community.document_loaders import CSVLoader, TextLoader
from langchain_core.documents import Document

# ── Resolve paths relative to this file ────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw")

CSV_FILES = [
    "diabetic_data.csv",
    "drug_interactions_openfda.csv",
    "symptom_precaution.csv",
    "dataset.csv",
]

MARKDOWN_FILES = [
    "parsed_nursing_plan.md",
]


def load_csv_files() -> list[Document]:
    """Load all CSV files row-by-row into Langchain Document objects."""
    all_docs = []
    for filename in CSV_FILES:
        filepath = os.path.join(BASE_DIR, filename)
        if not os.path.exists(filepath):
            print(f"  [WARNING] File not found, skipping: {filepath}")
            continue
        print(f"  Loading CSV: {filename}...")
        try:
            loader = CSVLoader(
                file_path=filepath,
                encoding="utf-8",
                csv_args={"delimiter": ","},
            )
            docs = loader.load()
            
            # Find the specific patient the dashboard uses to ensure it's in the DB
            target_patient_docs = [d for d in docs if "8222157" in d.page_content]
            
            # LIMIT to 500 rows to prevent the 3-hour embedding delay, but ADD the target patient
            docs = target_patient_docs + docs[:500]
            
            # Hybrid Search Prep: Extract patient_nbr and attach to metadata
            import re
            for d in docs:
                match = re.search(r"patient_nbr:\s*(\d+)", d.page_content)
                if match:
                    d.metadata["patient_nbr"] = match.group(1)
            
            print(f"    Loaded {len(docs)} rows from {filename} (with metadata)")
            all_docs.extend(docs)
        except Exception as e:
            print(f"  [ERROR] Failed to load {filename}: {e}")
    return all_docs


def load_markdown_files() -> list[Document]:
    """Load all Markdown files into Langchain Document objects."""
    all_docs = []
    for filename in MARKDOWN_FILES:
        filepath = os.path.join(BASE_DIR, filename)
        if not os.path.exists(filepath):
            print(f"  [WARNING] File not found, skipping: {filepath}")
            continue
        print(f"  Loading Markdown: {filename}...")
        try:
            loader = TextLoader(file_path=filepath, encoding="utf-8")
            docs = loader.load()
            print(f"    Loaded {len(docs)} document(s) from {filename}")
            all_docs.extend(docs)
        except Exception as e:
            print(f"  [ERROR] Failed to load {filename}: {e}")
    return all_docs


def load_all_documents() -> list[Document]:
    """Load ALL raw data files and return a single combined list of Documents."""
    print("\n[STEP 1] Loading all raw data files...")
    csv_docs = load_csv_files()
    md_docs = load_markdown_files()
    total = csv_docs + md_docs
    print(f"\n  Total documents loaded: {len(total)}")
    return total
