"""
Phase 3 - Step 1: Schema Builder
==================================
Connects to TigerGraph Cloud and deploys the complete
Healthcare GraphRAG schema.

Vertices:   Patient, Disease, Symptom, Medication, Precaution, NursingPlan
Edges:      HAS_DIAGNOSIS, PRESCRIBED, HAS_SYMPTOM, HAS_NURSING_PLAN,
            REQUIRES_PRECAUTION, INTERACTS_WITH

Run this ONCE before ingesting any data.
"""

import os
import sys
from dotenv import load_dotenv
import pyTigerGraph as tg

# ── Load credentials from config/.env ─────────────────────────────────────────
ENV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "config", ".env")
load_dotenv(ENV_PATH)

TG_HOST  = os.getenv("TG_HOST")
TG_GRAPH = os.getenv("TG_GRAPH")
TG_TOKEN = os.getenv("TG_TOKEN")

def connect():
    print("Connecting to TigerGraph Cloud...")
    conn = tg.TigerGraphConnection(
        host=TG_HOST,
        graphname=TG_GRAPH,
        apiToken=TG_TOKEN,
        tgCloud=True,
    )
    print(f"  Connected to graph: {TG_GRAPH}")
    return conn

def build_schema(conn):
    print("\nDeploying schema to TigerGraph Cloud...")

    gsql = f"""
    USE GLOBAL
    DROP ALL

    /* ══════════════════════════════════
       VERTEX DEFINITIONS
       ══════════════════════════════════ */

    CREATE VERTEX Patient (
        PRIMARY_ID patient_nbr    STRING,
        race                      STRING,
        gender                    STRING,
        age                       STRING,
        time_in_hospital          INT,
        num_medications           INT,
        readmitted                STRING
    ) WITH STATS="OUTDEGREE_BY_EDGETYPE"

    CREATE VERTEX Disease (
        PRIMARY_ID name  STRING,
        display_name     STRING
    ) WITH STATS="OUTDEGREE_BY_EDGETYPE"

    CREATE VERTEX Symptom (
        PRIMARY_ID name  STRING
    ) WITH STATS="OUTDEGREE_BY_EDGETYPE"

    CREATE VERTEX Medication (
        PRIMARY_ID name  STRING
    ) WITH STATS="OUTDEGREE_BY_EDGETYPE"

    CREATE VERTEX Precaution (
        PRIMARY_ID description  STRING
    ) WITH STATS="OUTDEGREE_BY_EDGETYPE"

    CREATE VERTEX NursingPlan (
        PRIMARY_ID plan_id       STRING,
        disease_name             STRING,
        nursing_diagnosis        STRING,
        source                   STRING
    ) WITH STATS="OUTDEGREE_BY_EDGETYPE"

    /* ══════════════════════════════════
       EDGE DEFINITIONS
       ══════════════════════════════════ */

    CREATE DIRECTED EDGE HAS_DIAGNOSIS (
        FROM Patient, TO Disease
    )

    CREATE DIRECTED EDGE PRESCRIBED (
        FROM Patient, TO Medication
    )

    CREATE DIRECTED EDGE HAS_SYMPTOM (
        FROM Disease, TO Symptom
    )

    CREATE DIRECTED EDGE REQUIRES_PRECAUTION (
        FROM Disease, TO Precaution
    )

    CREATE DIRECTED EDGE HAS_NURSING_PLAN (
        FROM Disease, TO NursingPlan
    )

    CREATE DIRECTED EDGE INTERACTS_WITH (
        FROM Medication, TO Medication,
        interaction_type  STRING,
        severity          STRING,
        source            STRING
    )

    CREATE GRAPH {TG_GRAPH} (Patient, Disease, Symptom, Medication, Precaution, NursingPlan, HAS_DIAGNOSIS, PRESCRIBED, HAS_SYMPTOM, REQUIRES_PRECAUTION, HAS_NURSING_PLAN, INTERACTS_WITH)
    """

    result = conn.gsql(gsql)
    print(result)
    print("\n[SUCCESS] Schema deployed successfully!")

def verify(conn):
    print("\nVerifying schema...")
    try:
        info = conn.getSchema()
        vtypes = [v["Name"] for v in info.get("VertexTypes", [])]
        etypes = [e["Name"] for e in info.get("EdgeTypes", [])]
        print(f"  Vertices ({len(vtypes)}): {vtypes}")
        print(f"  Edges    ({len(etypes)}): {etypes}")
    except Exception as e:
        print(f"  Could not verify schema: {e}")

if __name__ == "__main__":
    conn = connect()
    build_schema(conn)
    verify(conn)
