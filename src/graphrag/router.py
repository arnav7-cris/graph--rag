"""
GraphRAG Intent Router
========================
The "front door" for every user query.

This module intercepts a raw natural language question and uses an LLM to
extract structured entities from it:
  - patient_id    : A 7 or 8-digit patient number (e.g. "8222157")
  - disease       : A disease or diagnosis name (e.g. "Diabetes", "ICD-9 250.83")
  - proposed_drug : A medication being asked about (e.g. "insulin", "metformin")

Based on what is extracted, it sets the "pathway":
  - "patient"  --> Pathway A: Full 5-hop TigerGraph patient traversal
  - "general"  --> Pathway B: Disease/Medication node traversal (no patient)

Output is a clean Python dict so the server.py can route accordingly.
"""

import os
import re
import json
from groq import Groq
from dotenv import load_dotenv

# ── Credentials ────────────────────────────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "..")
ENV_PATH = os.path.join(BASE_DIR, "config", ".env")
load_dotenv(ENV_PATH)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL   = "llama-3.3-70b-versatile"

# ── Groq Client ────────────────────────────────────────────────────────────────
_groq_client = None

def get_groq_client() -> Groq:
    global _groq_client
    if _groq_client is None:
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set in your config/.env file!")
        _groq_client = Groq(api_key=GROQ_API_KEY)
    return _groq_client


# ── Regex Fallback (fast pre-check before hitting LLM) ────────────────────────
def _regex_extract_patient_id(query: str) -> str | None:
    """
    Quickly scan the query for a 7 or 8-digit number.
    This avoids spending an LLM call when the answer is obvious.
    """
    match = re.search(r"\b(\d{7,8})\b", query)
    return match.group(1) if match else None


# ── Main Router Function ───────────────────────────────────────────────────────
def route_query(query: str) -> dict:
    """
    Analyzes a natural language query and returns a structured routing dict.

    Returns a dict with keys:
      - pathway       : "patient" or "general"
      - patient_id    : str or None
      - disease       : str or None
      - proposed_drug : str or None
      - original_query: str  (the original question, passed down to the generator)

    Example outputs:
      "What is the treatment for patient 8222157 on insulin?"
      --> { "pathway": "patient", "patient_id": "8222157", "disease": None,
            "proposed_drug": "insulin", "original_query": "..." }

      "What are the nursing plans for Diabetes?"
      --> { "pathway": "general", "patient_id": None, "disease": "Diabetes",
            "proposed_drug": None, "original_query": "..." }
    """

    # ── Step 1: Fast Regex Check for Patient ID ────────────────────────────────
    regex_patient_id = _regex_extract_patient_id(query)

    # ── Step 2: LLM Extraction ─────────────────────────────────────────────────
    system_prompt = """You are a medical query entity extractor. 
Your ONLY job is to extract structured entities from the user's question.
You must respond with ONLY a valid JSON object. No extra text, no markdown, no explanation.

Extract these fields:
- "patient_id": A 7 or 8-digit numeric patient ID found in the query. Return null if not found.
- "disease": Any disease, condition, or diagnosis mentioned (e.g. "Diabetes", "Hypertension"). Return null if not found.
- "proposed_drug": Any medication, drug, or medicine mentioned (e.g. "insulin", "metformin"). Return null if not found.

Example response format:
{"patient_id": "8222157", "disease": "Diabetes", "proposed_drug": "insulin"}
{"patient_id": null, "disease": "Diabetes", "proposed_drug": null}
{"patient_id": null, "disease": null, "proposed_drug": "metformin"}"""

    user_prompt = f"Extract entities from this medical query: \"{query}\""

    try:
        client = get_groq_client()
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
            temperature=0.0,
            max_tokens=150,
        )

        raw_text = response.choices[0].message.content.strip()

        # Clean potential markdown code fences
        raw_text = re.sub(r"```json|```", "", raw_text).strip()

        extracted = json.loads(raw_text)

    except json.JSONDecodeError:
        # If LLM gave bad JSON, fall back to regex result only
        print(f"  [Router] WARNING: LLM returned invalid JSON. Falling back to regex.")
        extracted = {
            "patient_id"    : regex_patient_id,
            "disease"       : None,
            "proposed_drug" : None,
        }
    except Exception as e:
        print(f"  [Router] ERROR during LLM extraction: {e}. Using regex fallback.")
        extracted = {
            "patient_id"    : regex_patient_id,
            "disease"       : None,
            "proposed_drug" : None,
        }

    # ── Step 3: Regex overrides LLM if LLM missed a numeric ID ────────────────
    # The LLM sometimes misses pure numeric IDs, regex is more reliable for those
    if not extracted.get("patient_id") and regex_patient_id:
        extracted["patient_id"] = regex_patient_id

    # ── Step 4: Determine the Pathway ─────────────────────────────────────────
    patient_id    = str(extracted.get("patient_id")).strip() if extracted.get("patient_id") else None
    disease       = str(extracted.get("disease")).strip()       if extracted.get("disease")    else None
    proposed_drug = str(extracted.get("proposed_drug")).strip() if extracted.get("proposed_drug") else None

    if patient_id:
        pathway = "patient"
    else:
        pathway = "general"

    result = {
        "pathway"       : pathway,
        "patient_id"    : patient_id,
        "disease"       : disease,
        "proposed_drug" : proposed_drug,
        "original_query": query,
    }

    print(f"  [Router] Pathway: '{pathway}' | Patient: {patient_id} | Disease: {disease} | Drug: {proposed_drug}")

    return result


# ── Quick Test ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    test_queries = [
        "Patient 8222157 has Diabetes. What are the nursing care plans and is it safe to prescribe insulin?",
        "What are the causes and precautions for Hypertension?",
        "Is metformin safe for a diabetic patient?",
        "55629189 has been readmitted. What are the clinical precautions we should take?",
        "What is the nursing plan for a patient diagnosed with ICD-9 250.83?",
    ]

    print("=" * 65)
    print("  GraphRAG Router Test")
    print("=" * 65)

    for i, q in enumerate(test_queries, 1):
        print(f"\n[Test {i}] Query: \"{q}\"")
        result = route_query(q)
        print(f"  --> Pathway       : {result['pathway']}")
        print(f"  --> Patient ID    : {result['patient_id']}")
        print(f"  --> Disease       : {result['disease']}")
        print(f"  --> Proposed Drug : {result['proposed_drug']}")
        print("-" * 65)
