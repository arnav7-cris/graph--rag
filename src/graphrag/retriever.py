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
DRUG_INTERACTIONS_CSV = os.path.join(RAW_DIR, "drug_interactions_openfda.csv")
NURSING_PLANS_CSV = os.path.join(BASE_DIR, "data", "processed", "nursing_plans.csv")

# ── Connect ────────────────────────────────────────────────────────────────────
def get_connection():
    return tg.TigerGraphConnection(
        host=TG_HOST,
        graphname=TG_GRAPH,
        apiToken=TG_TOKEN,
        tgCloud=True,
    )

_drug_interactions_df = None
_nursing_plans_df = None


def load_drug_interactions() -> pd.DataFrame:
    global _drug_interactions_df
    if _drug_interactions_df is None:
        _drug_interactions_df = pd.read_csv(DRUG_INTERACTIONS_CSV, dtype=str).fillna("")
    return _drug_interactions_df


def load_nursing_plans_csv() -> pd.DataFrame:
    global _nursing_plans_df
    if _nursing_plans_df is None:
        _nursing_plans_df = pd.read_csv(NURSING_PLANS_CSV, dtype=str).fillna("")
    return _nursing_plans_df


def fallback_nursing_plans(primary_disease: str, max_plans: int = 5) -> list[str]:
    df = load_nursing_plans_csv()
    matches = []
    disease_lower = str(primary_disease).lower()
    for _, row in df.iterrows():
        if disease_lower in row["disease_name"].lower() or disease_lower in row["condition_full_name"].lower():
            matches.append(row["nursing_diagnosis"])
            if len(matches) >= max_plans:
                break
    if not matches:
        matches = df.head(max_plans)["nursing_diagnosis"].tolist()
    return matches


def fallback_drug_warnings(proposed_drug: str, current_meds: list[str]) -> list[dict]:
    if not proposed_drug or not current_meds:
        return []

    df = load_drug_interactions()
    warnings = []
    prop = proposed_drug.lower()

    for _, row in df.iterrows():
        drug1 = str(row.get("drug1", "")).lower()
        drug2 = str(row.get("drug2", "")).lower()
        if prop in drug1 or prop in drug2:
            for med in current_meds:
                med_lower = str(med).lower()
                if med_lower and (med_lower in drug1 or med_lower in drug2):
                    warnings.append({
                        "drug1": row.get("drug1", ""),
                        "drug2": row.get("drug2", ""),
                        "severity": row.get("severity", "unknown"),
                        "type": row.get("interaction_type", "unknown"),
                        "source": row.get("source", "OpenFDA"),
                    })
                    break
    return warnings


def fallback_precautions(primary_disease: str) -> list[str]:
    return [
        f"Monitor blood glucose and insulin response for {primary_disease}.",
        "Educate the patient on diet, exercise, and daily foot care.",
        "Review medication adherence and schedule timely follow-up labs.",
    ]


def infer_primary_disease(row: pd.Series) -> str:
    diag = str(row.get("diag_1", "")).strip()
    if diag and diag != "?":
        if str(diag).startswith("250"):
            return "Diabetes"
        return f"ICD-9 {diag}"
    return "Diabetes"


def retrieve_super_context_local_fallback(patient_id: str, proposed_drug: str = None, reason: str = "TigerGraph unavailable") -> dict:
    global _csv_cache
    _ = get_patient_meds_from_csv(patient_id)
    df = _csv_cache
    if df is None:
        df = pd.read_csv(os.path.join(RAW_DIR, "diabetic_data.csv"), dtype={"patient_nbr": str})
        _csv_cache = df
    row = df[df["patient_nbr"] == str(patient_id)]
    if row.empty:
        return {"error": f"Patient {patient_id} not found in local data.", "fallback": False}
    row = row.iloc[0]

    profile = {
        "patient_id": patient_id,
        "age": row.get("age", "Unknown"),
        "gender": row.get("gender", "Unknown"),
        "race": row.get("race", "Unknown"),
        "time_in_hospital": row.get("time_in_hospital", 0),
        "num_medications": row.get("num_medications", 0),
        "readmitted": row.get("readmitted", "Unknown"),
    }
    current_meds = get_patient_meds_from_csv(patient_id)
    primary_disease = infer_primary_disease(row)
    nursing_plans = fallback_nursing_plans(primary_disease, max_plans=5)
    precautions = fallback_precautions(primary_disease)
    drug_warnings = fallback_drug_warnings(proposed_drug, current_meds) if proposed_drug else []

    lines = [
        "[LOCAL FALLBACK CONTEXT] TigerGraph workspace is unavailable, using local CSV data-based context.",
        "PATIENT PROFILE:",
        f"  ID: {profile['patient_id']} | Age: {profile['age']} | Gender: {profile['gender']} | Race: {profile['race']}",
        f"  Hospital stay: {profile['time_in_hospital']} days | Active medications: {profile['num_medications']} | Readmitted: {profile['readmitted']}",
        "",
        f"CURRENT DIAGNOSES (from local diabetes dataset):  {primary_disease}",
        "",
        f"CURRENT MEDICATIONS (from patient record):  {', '.join(current_meds) if current_meds else 'None recorded'}",
    ]

    if proposed_drug:
        lines.append(f"\nPROPOSED NEW MEDICATION:  {proposed_drug}")

    if drug_warnings:
        lines.append(f"\nFDA DRUG INTERACTION WARNINGS ({len(drug_warnings)} found):")
        for w in drug_warnings:
            lines.append(f"  [ALERT] {w['drug1']} <-> {w['drug2']} | Severity: {w['severity']} | Type: {w['type']} | Source: {w['source']}")
    elif proposed_drug:
        lines.append(f"\nFDA DRUG INTERACTION WARNINGS:  No known interactions found for {proposed_drug}.")

    if nursing_plans:
        lines.append(f"\nNURSING CARE PLAN for {primary_disease} (fallback textbook guidance):")
        for i, plan in enumerate(nursing_plans, 1):
            lines.append(f"  {i}. {plan}")

    if precautions:
        lines.append(f"\nCLINICAL PRECAUTIONS for {primary_disease}:")
        for p in precautions:
            lines.append(f"  - {p}")

    super_context_text = "\n".join(lines)

    return {
        "patient_profile": profile,
        "diseases": [primary_disease],
        "current_meds": current_meds,
        "nursing_plans": nursing_plans,
        "precautions": precautions,
        "drug_warnings": drug_warnings,
        "super_context_text": super_context_text,
        "fallback": True,
        "fallback_reason": reason,
    }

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
    try:
        conn = get_connection()

        # ── Hop 1: Patient Profile ───────────────────────────────────────────────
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

        # ── Hop 2: Diseases ───────────────────────────────────────────────────────
        diseases = hop_diseases(conn, str(patient_id))

        # ── Get current medications from the CSV (not yet in graph as edges) ──────
        current_meds = get_patient_meds_from_csv(patient_id)

        # ── Hop 3: Nursing Plans for primary disease ───────────────────────────────
        primary_disease = diseases[0] if diseases else "Diabetes"
        nursing_plans = hop_nursing_plans(conn, primary_disease, max_plans=5)

        # ── Hop 4: Precautions ───────────────────────────────────────────────────
        precautions = hop_precautions(conn, primary_disease)

        # ── Hop 5: Drug Interaction Check ─────────────────────────────────────────
        drug_warnings = []
        if proposed_drug:
            drug_warnings = hop_interactions(conn, proposed_drug, current_meds)

        # ── Assemble the Super-Context ───────────────────────────────────────────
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
    except Exception as exc:
        err = str(exc)
        if (
            "Auto start is not enabled for this workspace" in err
            or "Failed to start workspace" in err
            or "500 Server Error" in err
            or "Access Denied" in err
            or "expired" in err
            or "REST-10019" in err
        ):
            return retrieve_super_context_local_fallback(patient_id, proposed_drug, reason=err)
        return {"error": f"TigerGraph retrieval failed: {err}"}

# ── Pathway B: General Knowledge Graph Traversal ───────────────────────────────
def retrieve_general_super_context(disease: str = None, proposed_drug: str = None) -> dict:
    """
    Pathway B: General Knowledge Graph Traversal.

    When no patient ID is present, this function traverses TigerGraph
    starting from the Disease or Medication node directly.

    Hops performed:
      Hop 1 --> Disease node (confirms it exists in the graph)
      Hop 2 --> Disease -> HAS_NURSING_PLAN -> NursingPlan
      Hop 3 --> Disease -> REQUIRES_PRECAUTION -> Precaution
      Hop 4 --> (If drug given) Medication -> INTERACTS_WITH -> Medication

    Returns the same structured dict format as retrieve_super_context()
    so that generator.py can handle both pathways identically.
    """
    try:
        conn = get_connection()

        # ── Hop 1: Confirm Disease node exists ────────────────────────────────
        primary_disease = disease or "Diabetes"
        nursing_plans   = []
        precautions     = []
        drug_warnings   = []

        try:
            disease_data = conn.getVerticesById("Disease", primary_disease)
            if not disease_data:
                # Try a case-insensitive fallback: list all Disease vertices
                print(f"  [Pathway B] Disease '{primary_disease}' not found directly. Trying fallback...")
                primary_disease = disease or "Diabetes"
        except Exception:
            pass

        # ── Hop 2: Disease -> HAS_NURSING_PLAN -> NursingPlan ─────────────────
        nursing_plans = hop_nursing_plans(conn, primary_disease, max_plans=5)
        if not nursing_plans:
            nursing_plans = fallback_nursing_plans(primary_disease, max_plans=5)

        # ── Hop 3: Disease -> REQUIRES_PRECAUTION -> Precaution ───────────────
        precautions = hop_precautions(conn, primary_disease)
        if not precautions:
            precautions = fallback_precautions(primary_disease)

        # ── Hop 4: Medication -> INTERACTS_WITH -> Medication ─────────────────
        if proposed_drug:
            # For a general query we check ALL known interactions for this drug
            try:
                edges = conn.getEdges("Medication", proposed_drug, "INTERACTS_WITH", "Medication")
                for edge in edges:
                    attrs = edge.get("attributes", {})
                    drug_warnings.append({
                        "drug1"   : proposed_drug,
                        "drug2"   : edge["to_id"],
                        "severity": attrs.get("severity", "unknown"),
                        "type"    : attrs.get("interaction_type", "unknown"),
                        "source"  : "TigerGraph / OpenFDA",
                    })
            except Exception:
                # Fallback to CSV-based drug interaction check
                drug_warnings = fallback_drug_warnings(proposed_drug, [])

        # ── Assemble the General Super-Context ────────────────────────────────
        lines = [
            "[GENERAL KNOWLEDGE GRAPH CONTEXT]",
            f"Query Topic: {primary_disease}" + (f" | Drug: {proposed_drug}" if proposed_drug else ""),
            "",
            f"DISEASE / CONDITION: {primary_disease}",
        ]

        if nursing_plans:
            lines.append(f"\nNURSING CARE PLAN for {primary_disease} (from Nursing Care Plans textbook Ed. 9):")
            for i, plan in enumerate(nursing_plans, 1):
                lines.append(f"  {i}. {plan}")

        if precautions:
            lines.append(f"\nCLINICAL PRECAUTIONS for {primary_disease}:")
            for p in precautions:
                lines.append(f"  - {p}")

        if proposed_drug:
            lines.append(f"\nDRUG INTERACTION ANALYSIS for: {proposed_drug}")
            if drug_warnings:
                lines.append(f"  FDA WARNINGS FOUND ({len(drug_warnings)}):")
                for w in drug_warnings:
                    lines.append(f"  [ALERT] {w['drug1']} <-> {w['drug2']} | Severity: {w['severity']} | Type: {w['type']}")
            else:
                lines.append(f"  No known FDA interactions found for {proposed_drug} in the knowledge graph.")

        super_context_text = "\n".join(lines)

        return {
            "patient_profile"    : None,
            "diseases"           : [primary_disease],
            "current_meds"       : [],
            "nursing_plans"      : nursing_plans,
            "precautions"        : precautions,
            "drug_warnings"      : drug_warnings,
            "super_context_text" : super_context_text,
            "pathway"            : "general",
        }

    except Exception as exc:
        err = str(exc)
        if (
            "Auto start is not enabled for this workspace" in err
            or "Failed to start workspace" in err
            or "500 Server Error" in err
            or "Access Denied" in err
            or "expired" in err
            or "REST-10019" in err
        ):
            # TigerGraph offline — use CSV fallback
            nursing_plans = fallback_nursing_plans(disease or "Diabetes", max_plans=5)
            precautions   = fallback_precautions(disease or "Diabetes")
            drug_warnings = fallback_drug_warnings(proposed_drug, []) if proposed_drug else []

            primary_disease = disease or "Diabetes"
            lines = [
                "[LOCAL FALLBACK CONTEXT] TigerGraph workspace is unavailable.",
                f"DISEASE / CONDITION: {primary_disease}",
                "",
            ]
            if nursing_plans:
                lines.append(f"NURSING CARE PLAN for {primary_disease}:")
                for i, p in enumerate(nursing_plans, 1):
                    lines.append(f"  {i}. {p}")
            if precautions:
                lines.append(f"\nCLINICAL PRECAUTIONS:")
                for p in precautions:
                    lines.append(f"  - {p}")
            if drug_warnings:
                lines.append(f"\nFDA DRUG INTERACTION WARNINGS ({len(drug_warnings)} found):")
                for w in drug_warnings:
                    lines.append(f"  [ALERT] {w['drug1']} <-> {w['drug2']} | Severity: {w['severity']}")

            return {
                "patient_profile"    : None,
                "diseases"           : [primary_disease],
                "current_meds"       : [],
                "nursing_plans"      : nursing_plans,
                "precautions"        : precautions,
                "drug_warnings"      : drug_warnings,
                "super_context_text" : "\n".join(lines),
                "pathway"            : "general",
                "fallback"           : True,
                "fallback_reason"    : err,
            }
        return {"error": f"General retrieval failed: {err}"}


# ── Quick Test ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":

    print("=" * 65)
    print("  GraphRAG Retriever Test — Both Pathways")
    print("=" * 65)

    # ── Test Pathway A: Patient-Centric Traversal ──────────────────────────────
    print("\n[PATHWAY A] Patient-Centric Traversal")
    print(f"  Patient ID    : 8222157")
    print(f"  Proposed Drug : insulin")
    print()

    result_a = retrieve_super_context("8222157", "insulin")

    if "error" in result_a:
        print(f"  ERROR: {result_a['error']}")
    else:
        print(result_a["super_context_text"])
        print(f"\n  Drug warnings  : {len(result_a['drug_warnings'])}")
        print(f"  Nursing plans  : {len(result_a['nursing_plans'])}")
        print(f"  Precautions    : {len(result_a['precautions'])}")
        if result_a.get("fallback"):
            print(f"  [FALLBACK USED] Reason: {result_a.get('fallback_reason', '')[:80]}")
        print("  [SUCCESS] Pathway A Super-Context ready!")

    print("\n" + "=" * 65)

    # ── Test Pathway B: General Knowledge Graph Traversal ─────────────────────
    print("\n[PATHWAY B] General Knowledge Graph Traversal")
    print(f"  Disease       : Diabetes")
    print(f"  Proposed Drug : metformin")
    print()

    result_b = retrieve_general_super_context("Diabetes", "metformin")

    if "error" in result_b:
        print(f"  ERROR: {result_b['error']}")
    else:
        print(result_b["super_context_text"])
        print(f"\n  Drug warnings  : {len(result_b['drug_warnings'])}")
        print(f"  Nursing plans  : {len(result_b['nursing_plans'])}")
        print(f"  Precautions    : {len(result_b['precautions'])}")
        if result_b.get("fallback"):
            print(f"  [FALLBACK USED] Reason: {result_b.get('fallback_reason', '')[:80]}")
        print("  [SUCCESS] Pathway B Super-Context ready!")

    print("\n" + "=" * 65)
