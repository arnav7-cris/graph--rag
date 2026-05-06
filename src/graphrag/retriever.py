"""
Phase 4: GraphRAG Retrieval Engine
=====================================
The "brain" of multi-hop reasoning.

Given a Patient ID and a proposed medication, this script:
  Hop 1 --> Fetches the Patient profile from TigerGraph
  Hop 2 --> Traverses Patient -> HAS_DIAGNOSIS -> Disease
  Hop 3 --> Traverses Disease -> HAS_NURSING_PLAN -> NursingPlan (top 5)
  Hop 4 --> Traverses Disease -> REQUIRES_PRECAUTION -> Precaution
  Hop 5 --> Traverses Medication -> INTERACTS_WITH -> Medication
            to check for FDA-flagged drug interaction warnings

Finally, assembles all the above into a single "Super-Context" string
that gets handed to Gemini in Phase 5.
"""

import os
import pandas as pd
from dotenv import load_dotenv
import pyTigerGraph as tg

# ── Credentials ────────────────────────────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "..")
ENV_PATH = os.path.join(BASE_DIR, "config", ".env")
RAW_DIR  = os.path.join(BASE_DIR, "data", "raw")

load_dotenv(ENV_PATH)

TG_HOST  = os.getenv("TG_HOST")
TG_GRAPH = os.getenv("TG_GRAPH")
TG_TOKEN = os.getenv("TG_TOKEN")

# Medication columns in the diabetic CSV that we treat as active prescriptions
# (value is not 'No' means the patient is ON that drug)
DIABETIC_MED_COLS = [
    "metformin", "repaglinide", "glimepiride", "glipizide", "glyburide",
    "pioglitazone", "rosiglitazone", "insulin",
]

# ── Connect ────────────────────────────────────────────────────────────────────
def get_connection():
    return tg.TigerGraphConnection(
        host=TG_HOST,
        graphname=TG_GRAPH,
        apiToken=TG_TOKEN,
        tgCloud=True,
    )

# ── Hop helpers ────────────────────────────────────────────────────────────────
def hop_diseases(conn, patient_id: str) -> list[str]:
    """Hop 2: Patient -> HAS_DIAGNOSIS -> Disease"""
    edges = conn.getEdges("Patient", patient_id, "HAS_DIAGNOSIS", "Disease")
    return [e["to_id"] for e in edges] if edges else ["Diabetes"]

def hop_nursing_plans(conn, disease: str, max_plans: int = 5) -> list[str]:
    """Hop 3: Disease -> HAS_NURSING_PLAN -> NursingPlan"""
    edges = conn.getEdges("Disease", disease, "HAS_NURSING_PLAN", "NursingPlan")
    plan_ids = [e["to_id"] for e in edges[:max_plans]] if edges else []
    plans = []
    for pid in plan_ids:
        vdata = conn.getVerticesById("NursingPlan", pid)
        if vdata:
            attrs = vdata[0].get("attributes", {})
            plans.append(attrs.get("nursing_diagnosis", pid))
    return plans

def hop_precautions(conn, disease: str) -> list[str]:
    """Hop 4: Disease -> REQUIRES_PRECAUTION -> Precaution"""
    edges = conn.getEdges("Disease", disease, "REQUIRES_PRECAUTION", "Precaution")
    return [e["to_id"] for e in edges] if edges else []

def hop_interactions(conn, proposed_drug: str, current_meds: list[str]) -> list[dict]:
    """Hop 5: Check proposed_drug -INTERACTS_WITH-> any current medication"""
    warnings = []
    try:
        # Get all interactions for the proposed drug
        edges = conn.getEdges("Medication", proposed_drug, "INTERACTS_WITH", "Medication")
        for edge in edges:
            target_drug = edge["to_id"].lower()
            for med in current_meds:
                if med.lower() in target_drug or target_drug in med.lower():
                    attrs = edge.get("attributes", {})
                    warnings.append({
                        "drug1": proposed_drug,
                        "drug2": edge["to_id"],
                        "severity": attrs.get("severity", "unknown"),
                        "type": attrs.get("interaction_type", "unknown"),
                    })
    except Exception:
        pass
    return warnings

# ── Patient medication lookup from original CSV ─────────────────────────────────
_csv_cache = None
def get_patient_meds_from_csv(patient_id: str) -> list[str]:
    """Read the diabetic CSV to find which drugs this patient is actively taking."""
    global _csv_cache
    if _csv_cache is None:
        _csv_cache = pd.read_csv(os.path.join(RAW_DIR, "diabetic_data.csv"),
                                 dtype={"patient_nbr": str})
    row = _csv_cache[_csv_cache["patient_nbr"] == str(patient_id)]
    if row.empty:
        return []
    row = row.iloc[0]
    active = [col for col in DIABETIC_MED_COLS if str(row.get(col, "No")).lower() != "no"]
    return active

# ── Main Retrieval Function ─────────────────────────────────────────────────────
def retrieve_super_context(patient_id: str, proposed_drug: str = None) -> dict:
    """
    Runs all graph hops and returns a structured dict with:
      - patient_profile
      - diseases
      - current_meds
      - nursing_plans
      - precautions
      - drug_warnings
      - super_context_text  <-- the final paragraph fed to Gemini
    """
    conn = get_connection()

    # ── Hop 1: Patient Profile ──────────────────────────────────────────────────
    patient_data = conn.getVerticesById("Patient", str(patient_id))
    if not patient_data:
        return {"error": f"Patient {patient_id} not found in TigerGraph."}
    attrs = patient_data[0].get("attributes", {})
    profile = {
        "patient_id"      : patient_id,
        "age"             : attrs.get("age", "Unknown"),
        "gender"          : attrs.get("gender", "Unknown"),
        "race"            : attrs.get("race", "Unknown"),
        "time_in_hospital": attrs.get("time_in_hospital", 0),
        "num_medications" : attrs.get("num_medications", 0),
        "readmitted"      : attrs.get("readmitted", "Unknown"),
    }

    # ── Hop 2: Diseases ─────────────────────────────────────────────────────────
    diseases = hop_diseases(conn, str(patient_id))

    # ── Get current medications from the CSV (not yet in graph as edges) ────────
    current_meds = get_patient_meds_from_csv(patient_id)

    # ── Hop 3: Nursing Plans for primary disease ─────────────────────────────────
    primary_disease = diseases[0] if diseases else "Diabetes"
    nursing_plans = hop_nursing_plans(conn, primary_disease, max_plans=5)

    # ── Hop 4: Precautions ──────────────────────────────────────────────────────
    precautions = hop_precautions(conn, primary_disease)

    # ── Hop 5: Drug Interaction Check ───────────────────────────────────────────
    drug_warnings = []
    if proposed_drug:
        drug_warnings = hop_interactions(conn, proposed_drug, current_meds)

    # ── Assemble the Super-Context ───────────────────────────────────────────────
    lines = [
        f"PATIENT PROFILE:",
        f"  ID: {profile['patient_id']} | Age: {profile['age']} | Gender: {profile['gender']} | Race: {profile['race']}",
        f"  Hospital stay: {profile['time_in_hospital']} days | Active medications: {profile['num_medications']} | Readmitted: {profile['readmitted']}",
        f"",
        f"CURRENT DIAGNOSES (from TigerGraph):  {', '.join(diseases)}",
        f"",
        f"CURRENT MEDICATIONS (from patient record):  {', '.join(current_meds) if current_meds else 'None recorded'}",
    ]

    if proposed_drug:
        lines.append(f"\nPROPOSED NEW MEDICATION:  {proposed_drug}")

    if drug_warnings:
        lines.append(f"\nFDA DRUG INTERACTION WARNINGS ({len(drug_warnings)} found):")
        for w in drug_warnings:
            lines.append(f"  [ALERT] {w['drug1']} <-> {w['drug2']} | Severity: {w['severity']} | Type: {w['type']}")
    elif proposed_drug:
        lines.append(f"\nFDA DRUG INTERACTION WARNINGS:  No known interactions found for {proposed_drug}.")

    if nursing_plans:
        lines.append(f"\nNURSING CARE PLAN for {primary_disease} (from Nursing Care Plans textbook Ed. 9):")
        for i, plan in enumerate(nursing_plans, 1):
            lines.append(f"  {i}. {plan}")

    if precautions:
        lines.append(f"\nCLINICAL PRECAUTIONS for {primary_disease}:")
        for p in precautions:
            lines.append(f"  - {p}")

    super_context_text = "\n".join(lines)

    return {
        "patient_profile" : profile,
        "diseases"        : diseases,
        "current_meds"    : current_meds,
        "nursing_plans"   : nursing_plans,
        "precautions"     : precautions,
        "drug_warnings"   : drug_warnings,
        "super_context_text": super_context_text,
    }

# ── Quick Test ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    TEST_PATIENT  = "8222157"
    TEST_DRUG     = "insulin"

    print("=" * 60)
    print("  Phase 4: GraphRAG Retrieval Test")
    print("=" * 60)
    print(f"  Patient ID    : {TEST_PATIENT}")
    print(f"  Proposed Drug : {TEST_DRUG}")
    print()

    result = retrieve_super_context(TEST_PATIENT, TEST_DRUG)

    if "error" in result:
        print(f"ERROR: {result['error']}")
    else:
        print(result["super_context_text"])
        print()
        print(f"  Drug warnings found : {len(result['drug_warnings'])}")
        print(f"  Nursing plans pulled: {len(result['nursing_plans'])}")
        print(f"  Precautions pulled  : {len(result['precautions'])}")
        print("=" * 60)
        print("  [SUCCESS] Super-Context is ready for Gemini!")
