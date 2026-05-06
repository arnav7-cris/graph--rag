"""
Phase 3 - Step 2: Data Ingestion
==================================
Reads all processed CSVs and upserts every vertex and edge
into the TigerGraph Cloud graph.

Load order (respects dependencies):
  1. Disease vertices
  2. Symptom vertices      --> HAS_SYMPTOM edges
  3. Precaution vertices   --> REQUIRES_PRECAUTION edges
  4. NursingPlan vertices  --> HAS_NURSING_PLAN edges
  5. Medication vertices   --> INTERACTS_WITH edges
  6. Patient vertices      --> HAS_DIAGNOSIS edges
                           --> PRESCRIBED edges
"""

import os
import re
import pandas as pd
from dotenv import load_dotenv
import pyTigerGraph as tg

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR    = os.path.join(os.path.dirname(__file__), "..", "..")
RAW_DIR     = os.path.join(BASE_DIR, "data", "raw")
PROC_DIR    = os.path.join(BASE_DIR, "data", "processed")
ENV_PATH    = os.path.join(BASE_DIR, "config", ".env")

load_dotenv(ENV_PATH)

TG_HOST  = os.getenv("TG_HOST")
TG_GRAPH = os.getenv("TG_GRAPH")
TG_TOKEN = os.getenv("TG_TOKEN")

BATCH_SIZE = 5000  # Upload rows in batches to avoid memory overloads

# ─────────────────────────────────────────────────────────────────────────────
def connect():
    print("Connecting to TigerGraph Cloud...")
    conn = tg.TigerGraphConnection(
        host=TG_HOST,
        graphname=TG_GRAPH,
        apiToken=TG_TOKEN,
        tgCloud=True,
    )
    print(f"  Connected to graph: {TG_GRAPH}\n")
    return conn

# ─────────────────────────────────────────────────────────────────────────────
def upsert_in_batches(conn, df, vertex_or_edge, name, attr_dict):
    """Helper: upserts a large DataFrame in small batches."""
    total = len(df)
    uploaded = 0
    for start in range(0, total, BATCH_SIZE):
        chunk = df.iloc[start:start + BATCH_SIZE]
        if vertex_or_edge == "vertex":
            conn.upsertVertexDataFrame(chunk, name, v_id=attr_dict["id"], attributes=attr_dict["attrs"])
        else:
            conn.upsertEdgeDataFrame(
                chunk,
                sourceVertexType=attr_dict["src_type"],
                edgeType=name,
                targetVertexType=attr_dict["tgt_type"],
                from_id=attr_dict["from_id"],
                to_id=attr_dict["to_id"],
                attributes=attr_dict.get("attrs", {}),
            )
        uploaded += len(chunk)
        print(f"    Uploaded {uploaded:,} / {total:,}", end="\r")
    print(f"    Uploaded {total:,} / {total:,} -- DONE")

# ─────────────────────────────────────────────────────────────────────────────
def load_diseases_and_symptoms(conn):
    print("[1/6] Loading Diseases and Symptoms...")
    df = pd.read_csv(os.path.join(RAW_DIR, "dataset.csv"))

    # Disease vertices
    diseases = df[["Disease"]].drop_duplicates().rename(columns={"Disease": "name"})
    diseases["display_name"] = diseases["name"]
    upsert_in_batches(conn, diseases, "vertex", "Disease",
                      {"id": "name", "attrs": {"display_name": "display_name"}})
    print(f"  Diseases loaded: {len(diseases)}")

    # Symptom vertices + HAS_SYMPTOM edges
    symptom_cols = [c for c in df.columns if c.startswith("Symptom_")]
    symptom_rows = []
    for _, row in df.iterrows():
        for col in symptom_cols:
            sym = str(row[col]).strip()
            if sym and sym.lower() not in ("nan", ""):
                symptom_rows.append({"disease": row["Disease"], "symptom": sym})

    sym_df = pd.DataFrame(symptom_rows)

    # Unique Symptom vertices
    unique_syms = sym_df[["symptom"]].drop_duplicates().rename(columns={"symptom": "name"})
    upsert_in_batches(conn, unique_syms, "vertex", "Symptom", {"id": "name", "attrs": {}})

    # HAS_SYMPTOM edges
    upsert_in_batches(conn, sym_df, "edge", "HAS_SYMPTOM",
                      {"src_type": "Disease", "tgt_type": "Symptom",
                       "from_id": "disease", "to_id": "symptom"})
    print(f"  Symptoms loaded: {len(unique_syms)}, Edges: {len(sym_df)}")

# ─────────────────────────────────────────────────────────────────────────────
def load_precautions(conn):
    print("\n[2/6] Loading Precautions...")
    df = pd.read_csv(os.path.join(RAW_DIR, "symptom_precaution.csv"))

    prec_cols = [c for c in df.columns if c.startswith("Precaution_")]
    prec_rows = []
    for _, row in df.iterrows():
        for col in prec_cols:
            p = str(row[col]).strip()
            if p and p.lower() not in ("nan", ""):
                prec_rows.append({"disease": row["Disease"], "precaution": p})

    prec_df = pd.DataFrame(prec_rows)
    unique_precs = prec_df[["precaution"]].drop_duplicates().rename(columns={"precaution": "description"})

    upsert_in_batches(conn, unique_precs, "vertex", "Precaution",
                      {"id": "description", "attrs": {}})
    upsert_in_batches(conn, prec_df, "edge", "REQUIRES_PRECAUTION",
                      {"src_type": "Disease", "tgt_type": "Precaution",
                       "from_id": "disease", "to_id": "precaution"})
    print(f"  Precautions loaded: {len(unique_precs)}, Edges: {len(prec_df)}")

# ─────────────────────────────────────────────────────────────────────────────
def load_nursing_plans(conn):
    print("\n[3/6] Loading Nursing Plans...")
    df = pd.read_csv(os.path.join(PROC_DIR, "nursing_plans.csv"))
    df = df.drop_duplicates(subset=["disease_name", "nursing_diagnosis"])

    # Create a unique plan_id for each row
    df["plan_id"] = df["disease_name"].str.lower().str.replace(r'\W+', '_', regex=True) \
                    + "_" + df.index.astype(str)

    upsert_in_batches(conn, df, "vertex", "NursingPlan",
                      {"id": "plan_id",
                       "attrs": {"disease_name": "disease_name",
                                 "nursing_diagnosis": "nursing_diagnosis",
                                 "source": "source"}})

    # HAS_NURSING_PLAN edges: Disease -> NursingPlan
    edges = df[["disease_name", "plan_id"]].copy()
    upsert_in_batches(conn, edges, "edge", "HAS_NURSING_PLAN",
                      {"src_type": "Disease", "tgt_type": "NursingPlan",
                       "from_id": "disease_name", "to_id": "plan_id"})
    print(f"  NursingPlan nodes loaded: {len(df)}")

# ─────────────────────────────────────────────────────────────────────────────
def load_drug_interactions(conn):
    print("\n[4/6] Loading Drug Interactions (OpenFDA)...")
    df = pd.read_csv(os.path.join(RAW_DIR, "drug_interactions_openfda.csv"))

    # Medication vertices
    drugs = pd.concat([df["drug1"], df["drug2"]]).drop_duplicates().rename("name").to_frame()
    upsert_in_batches(conn, drugs, "vertex", "Medication", {"id": "name", "attrs": {}})

    # INTERACTS_WITH edges
    upsert_in_batches(conn, df, "edge", "INTERACTS_WITH",
                      {"src_type": "Medication", "tgt_type": "Medication",
                       "from_id": "drug1", "to_id": "drug2",
                       "attrs": {"interaction_type": "interaction_type",
                                 "severity": "severity",
                                 "source": "source"}})
    print(f"  Drugs loaded: {len(drugs)}, Interactions: {len(df)}")

# ─────────────────────────────────────────────────────────────────────────────
def load_patients(conn):
    print("\n[5/6] Loading 100k Patients (this will take a moment)...")
    df = pd.read_csv(os.path.join(RAW_DIR, "diabetic_data.csv"))

    # Keep only the columns our schema knows about
    patients = df[["patient_nbr", "race", "gender", "age",
                   "time_in_hospital", "num_medications", "readmitted"]].copy()
    patients = patients.drop_duplicates(subset=["patient_nbr"])
    patients["patient_nbr"] = patients["patient_nbr"].astype(str)
    patients["time_in_hospital"] = patients["time_in_hospital"].fillna(0).astype(int)
    patients["num_medications"] = patients["num_medications"].fillna(0).astype(int)

    upsert_in_batches(conn, patients, "vertex", "Patient",
                      {"id": "patient_nbr",
                       "attrs": {"race": "race", "gender": "gender",
                                 "age": "age",
                                 "time_in_hospital": "time_in_hospital",
                                 "num_medications": "num_medications",
                                 "readmitted": "readmitted"}})
    print(f"  Patients loaded: {len(patients):,}")

    # HAS_DIAGNOSIS edges using diabetesMed column (all have diabetes in this dataset)
    print("\n[6/6] Creating HAS_DIAGNOSIS edges (Patient -> Disease)...")
    diag_df = patients[["patient_nbr"]].copy()
    diag_df["disease"] = "Diabetes"
    upsert_in_batches(conn, diag_df, "edge", "HAS_DIAGNOSIS",
                      {"src_type": "Patient", "tgt_type": "Disease",
                       "from_id": "patient_nbr", "to_id": "disease"})
    print(f"  HAS_DIAGNOSIS edges: {len(diag_df):,}")

# ─────────────────────────────────────────────────────────────────────────────
def print_summary(conn):
    print("\n" + "=" * 60)
    print("  INGESTION COMPLETE - Final Vertex Counts")
    print("=" * 60)
    for v in ["Patient", "Disease", "Symptom", "Medication", "Precaution", "NursingPlan"]:
        try:
            count = conn.getVertexCount(v)
            print(f"  {v:<15}: {count:>10,}")
        except Exception:
            print(f"  {v:<15}: (could not fetch count)")
    print("=" * 60)

# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    conn = connect()
    load_diseases_and_symptoms(conn)
    load_precautions(conn)
    load_nursing_plans(conn)
    load_drug_interactions(conn)
    load_patients(conn)
    print_summary(conn)
