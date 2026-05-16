import os
import sys
import time
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Add src path to imports so we can import graphrag modules.
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
sys.path.append(BASE_DIR)

from graphrag.generator import generate_clinical_report
from graphrag.retriever import retrieve_super_context

# Load environment variables from config/.env
ENV_PATH = os.path.join(os.path.dirname(BASE_DIR), "config", ".env")
load_dotenv(ENV_PATH)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GROK_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-lite")

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

app = FastAPI(
    title="Healthcare GraphRAG API",
    description="LLM, basic RAG, and GraphRAG endpoints for the healthcare demo.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
NURSING_PLANS_CSV = os.path.join(DATA_DIR, "processed", "nursing_plans.csv")
DIABETIC_DATA_CSV = os.path.join(DATA_DIR, "raw", "diabetic_data.csv")
SYMPTOM_PRECAUTION_CSV = os.path.join(DATA_DIR, "raw", "symptom_precaution.csv")

_nursing_plans_df: Optional[pd.DataFrame] = None
_diabetic_data_df: Optional[pd.DataFrame] = None
_symptom_precautions_df: Optional[pd.DataFrame] = None


def load_nursing_plans() -> pd.DataFrame:
    global _nursing_plans_df
    if _nursing_plans_df is None:
        _nursing_plans_df = pd.read_csv(NURSING_PLANS_CSV, dtype=str).fillna("")
    return _nursing_plans_df


def load_diabetic_data() -> pd.DataFrame:
    global _diabetic_data_df
    if _diabetic_data_df is None:
        _diabetic_data_df = pd.read_csv(DIABETIC_DATA_CSV, dtype=str).fillna("")
    return _diabetic_data_df


def load_symptom_precautions() -> pd.DataFrame:
    global _symptom_precautions_df
    if _symptom_precautions_df is None:
        _symptom_precautions_df = pd.read_csv(SYMPTOM_PRECAUTION_CSV, dtype=str).fillna("")
    return _symptom_precautions_df


class LLMRequest(BaseModel):
    prompt: str


class BasicRAGRequest(BaseModel):
    query: str


class GraphRAGRequest(BaseModel):
    query: str


class PipelineResponse(BaseModel):
    response: str
    prompt: str
    duration_seconds: float
    source: str
    additional_context: Optional[Any] = None


def generate_gemini_response(prompt: str, system_instruction: Optional[str] = None) -> tuple[str, dict]:
    empty_usage = {"promptTokens": 0, "completionTokens": 0, "totalTokens": 0}
    if client is None:
        return (
            "[OFFLINE FALLBACK] Gemini/Grok API key is not configured. "
            "Returning a demo answer without live LLM generation."
        ), empty_usage

    config = types.GenerateContentConfig(temperature=0.2)
    if system_instruction:
        config.system_instruction = system_instruction

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=config,
        )
        usage = empty_usage
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            usage = {
                "promptTokens": response.usage_metadata.prompt_token_count,
                "completionTokens": response.usage_metadata.candidates_token_count,
                "totalTokens": response.usage_metadata.total_token_count
            }
        return response.text, usage
    except Exception as e:
        return f"**API Error:** {str(e)}", empty_usage


def build_basic_rag_context(query: str, max_docs: int = 5) -> tuple[str, dict[str, list[dict[str, str]]]]:
    plan_df = load_nursing_plans()
    symptom_df = load_symptom_precautions()
    query_lower = query.lower()

    nursing_matches = []
    for _, row in plan_df.iterrows():
        if (
            query_lower in str(row["disease_name"]).lower()
            or query_lower in str(row["condition_full_name"]).lower()
            or query_lower in str(row["nursing_diagnosis"]).lower()
        ):
            nursing_matches.append(row.to_dict())
            if len(nursing_matches) >= max_docs:
                break

    symptom_matches = []
    for _, row in symptom_df.iterrows():
        if query_lower in str(row["Disease"]).lower() or any(query_lower in str(row[f"Precaution_{i}"]).lower() for i in range(1, 5)):
            symptom_matches.append(row.to_dict())
            if len(symptom_matches) >= max_docs:
                break

    if not nursing_matches:
        nursing_matches = plan_df.head(max_docs).to_dict("records")
    if not symptom_matches:
        symptom_matches = symptom_df.head(max_docs).to_dict("records")

    context_lines = []
    for idx, row in enumerate(nursing_matches):
        context_lines.append(
            f"NURSING DOCUMENT {idx + 1}:"
            f"\n  disease_name: {row.get('disease_name', '')}"
            f"\n  condition_full_name: {row.get('condition_full_name', '')}"
            f"\n  nursing_diagnosis: {row.get('nursing_diagnosis', '')}"
            f"\n  source: {row.get('source', '')}"
        )

    for idx, row in enumerate(symptom_matches):
        context_lines.append(
            f"SYMPTOM PRECAUTION {idx + 1}:"
            f"\n  disease: {row.get('Disease', '')}"
            f"\n  precautions: {', '.join(str(row.get(f'Precaution_{i}', '')).strip() for i in range(1, 5) if row.get(f'Precaution_{i}', '') )}"
        )

    return "\n\n".join(context_lines), {
        "nursing_documents": nursing_matches,
        "symptom_precautions": symptom_matches,
    }


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "Healthcare GraphRAG API"}


@app.post("/api/llm", response_model=PipelineResponse)
def llm_endpoint(request: LLMRequest) -> PipelineResponse:
    start = time.time()
    prompt = f"Answer the following clinical query clearly and succinctly:\n\n{request.prompt}"

    try:
        response_text, usage = generate_gemini_response(prompt)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return PipelineResponse(
        response=response_text,
        prompt=prompt,
        duration_seconds=round(time.time() - start, 3),
        source="LLM Only",
        additional_context={"metrics": usage},
    )


@app.post("/api/basic-rag", response_model=PipelineResponse)
def basic_rag_endpoint(request: BasicRAGRequest) -> PipelineResponse:
    start = time.time()
    
    # Check if we should use the new advanced modular basic_rag instead
    try:
        from basic_rag.query import generate_basic_rag_report
        print("  [API] Using Modular Basic RAG with Hybrid Metadata Filtering")
        basic_rag_result = generate_basic_rag_report(request.query)
        
        return PipelineResponse(
            response=basic_rag_result["response"],
            prompt=request.query,
            duration_seconds=basic_rag_result["metrics"]["responseTime"],
            source="Basic RAG",
            additional_context={
                "retrieved_chunks": basic_rag_result.get("retrieved_chunks", 0),
                "metrics": basic_rag_result.get("metrics", {})
            },
        )
    except ImportError:
        pass # Fallback to the old basic rag below

    context, documents = build_basic_rag_context(request.query)

    prompt = (
        "You are a clinical decision support assistant. Use the retrieved clinical context below to answer the query. "
        "Do not invent medical facts beyond the provided context.\n\n"
        f"QUERY: {request.query}\n\n"
        "RETRIEVED CONTEXT:\n"
        f"{context}\n\n"
        "Answer the query using the context above. If the answer is not fully supported, say so clearly."
    )

    try:
        response_text, usage = generate_gemini_response(prompt)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return PipelineResponse(
        response=response_text,
        prompt=prompt,
        duration_seconds=round(time.time() - start, 3),
        source="Basic RAG",
        additional_context={
            "retrieved_documents": documents,
            "retrieved_context": context,
            "metrics": usage
        },
    )


from graphrag.router import route_query
from graphrag.retriever import retrieve_general_super_context

@app.post("/api/graph-rag", response_model=PipelineResponse)
def graph_rag_endpoint(request: GraphRAGRequest) -> PipelineResponse:
    start = time.time()

    # ── 1. Pass the natural language query to the Router ───────────────────────
    route_data = route_query(request.query)
    pathway = route_data["pathway"]
    patient_id = route_data["patient_id"]
    disease = route_data["disease"]
    proposed_drug = route_data["proposed_drug"]

    # ── 2. Call the correct retrieval pathway ──────────────────────────────────
    if pathway == "patient":
        print(f"  [API] Executing GraphRAG Pathway A (Patient: {patient_id})")
        graph_context = retrieve_super_context(patient_id, proposed_drug)
        report = generate_clinical_report(patient_id, proposed_drug)
    else:
        print(f"  [API] Executing GraphRAG Pathway B (General Disease: {disease})")
        graph_context = retrieve_general_super_context(disease, proposed_drug)
        
        super_context_text = graph_context["super_context_text"]
        drug_warnings      = graph_context["drug_warnings"]
        is_safe            = len(drug_warnings) == 0
        
        prompt = f"""
Below is the complete clinical graph data retrieved from the Medical Knowledge Graph.
A physician is asking: **"{request.query}"**

Please generate a full clinical advisory report based ONLY on this data.

=== RETRIEVED GRAPH CONTEXT ===
{super_context_text}
=== END OF CONTEXT ===

Generate a structured Markdown report with these exact sections:
## Safety Status
## Clinical Summary
## Drug Interaction Analysis
## Nursing Care Plan (Key Actions)
## Clinical Precautions
## AI Advisory Disclaimer
"""
        response_text, usage = generate_gemini_response(
            prompt,
            system_instruction="You are a Senior Clinical Advisor AI. Base ALL decisions ONLY on the data provided."
        )
        report = {
            "report": response_text,
            "super_context": super_context_text,
            "drug_warnings": drug_warnings,
            "safe": is_safe,
            "metrics": usage
        }

    if "error" in graph_context:
        raise HTTPException(status_code=404, detail=graph_context["error"])

    fallback_info = {}
    if graph_context.get("fallback"):
        fallback_info = {
            "fallback": True,
            "fallback_reason": graph_context.get("fallback_reason"),
        }

    return PipelineResponse(
        response=report["report"],
        prompt=graph_context["super_context_text"],
        duration_seconds=round(time.time() - start, 3),
        source=f"GraphRAG ({pathway.capitalize()} Pathway)",
        additional_context={
            "drug_warnings": report.get("drug_warnings", []),
            "safe": report.get("safe"),
            "super_context": report.get("super_context"),
            "extracted_entities": route_data,
            "metrics": report.get("metrics", {"promptTokens": 0, "completionTokens": 0, "totalTokens": 0}),
            **fallback_info,
        },
    )
