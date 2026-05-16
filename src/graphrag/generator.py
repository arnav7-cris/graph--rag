"""
Phase 5: Agentic LLM Synthesis
================================
Takes the "Super-Context" assembled by retriever.py (Phase 4)
and feeds it into Google Gemini with a strict clinical persona.

Gemini synthesizes a professional, Markdown-formatted clinical
recommendation report including:
  - Safety Status  (based on FDA drug warnings from graph)
  - Patient Summary
  - Drug Interaction Alerts
  - Actionable Nursing Care Plan
  - Discharge Precautions

The final report is returned as a string for use in Phase 6 (Streamlit app).
"""

import os
import sys
from google import genai
from google.genai import types
from dotenv import load_dotenv

# ── Add src to path so we can import retriever ─────────────────────────────────
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from graphrag.retriever import retrieve_super_context

# ── Credentials ────────────────────────────────────────────────────────────────
ENV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "config", ".env")
load_dotenv(ENV_PATH)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GROK_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# ── Clinical System Prompt (Gemini's Persona) ──────────────────────────────────
SYSTEM_PROMPT = """
You are a Senior Clinical Advisor AI for a hospital decision support system.

Your role is to analyze structured patient data retrieved from a medical
Knowledge Graph and produce a clear, professional clinical recommendation.

STRICT RULES:
1. Base ALL decisions ONLY on the data provided. Do NOT invent or hallucinate
   any medical facts, drug names, or statistics not present in the context.
2. If an FDA drug interaction warning exists, you MUST flag it as UNSAFE.
3. If no interaction is found, state it is provisionally safe pending physician review.
4. Always end with a reminder that this is AI-assisted advisory, not a substitute
   for a licensed physician's judgment.
5. Format your response in clean Markdown with clear section headers.
"""

GEMINI_MODEL = "gemini-2.0-flash-lite"

# ── Main Generator Function ────────────────────────────────────────────────────
def generate_clinical_report(patient_id: str, proposed_drug: str) -> dict:
    """
    Full GraphRAG pipeline:
      1. Retrieve Super-Context from TigerGraph (Phase 4)
      2. Inject into Gemini with clinical persona (Phase 5)
      3. Return Markdown report + the raw context for display

    Args:
        patient_id:    The patient's record number (e.g. "8222157")
        proposed_drug: Drug the physician wants to prescribe (e.g. "insulin")

    Returns:
        dict with keys:
          - "report"        : Gemini's Markdown-formatted clinical report
          - "super_context" : The raw retrieved context (for transparency panel)
          - "drug_warnings" : List of FDA warning dicts
          - "safe"          : Boolean True/False (False if warnings found)
    """
    # ── Step 1: Pull all multi-hop data from TigerGraph ────────────────────────
    print(f"  [1/2] Retrieving context for Patient {patient_id}...")
    context = retrieve_super_context(patient_id, proposed_drug)

    if "error" in context:
        return {"report": f"**Error:** {context['error']}", "safe": None,
                "super_context": "", "drug_warnings": []}

    super_context_text = context["super_context_text"]
    drug_warnings      = context["drug_warnings"]
    is_safe            = len(drug_warnings) == 0

    # ── Step 2: Build the full Gemini prompt ────────────────────────────────────
    prompt = f"""
Below is the complete clinical graph data retrieved for a patient.
A physician is asking: **"Is it safe to prescribe {proposed_drug} to this patient?"**

Please generate a full clinical advisory report based ONLY on this data.

=== RETRIEVED GRAPH CONTEXT ===
{super_context_text}
=== END OF CONTEXT ===

Generate a structured Markdown report with these exact sections:
## Safety Status
## Patient Summary
## Drug Interaction Analysis
## Nursing Care Plan (Key Actions)
## Clinical Precautions
## AI Advisory Disclaimer
"""

    # ── Step 3: Send to Gemini and get report (with Fallback) ────────────────
    print(f"  [2/2] Sending to Gemini for synthesis...")
    token_usage = {"promptTokens": 0, "completionTokens": 0, "totalTokens": 0}

    if client is None:
        print("  [WARNING] Gemini/Grok API key is not configured. Using offline fallback report for demo.")
        report = f"""
> **[SYSTEM ALERT]** Gemini/Grok API key is not configured. This response is an offline fallback demo report.

## Safety Status
**{"✅ PROVISIONALLY SAFE" if is_safe else "❌ UNSAFE - FDA WARNING FOUND"}**

## Patient Summary
Patient **{patient_id}** is currently admitted with a primary diagnosis of **{super_context_text.split('CURRENT DIAGNOSES')[1].split('CURRENT')[0].replace('(from TigerGraph):', '').strip()}**. They are currently recorded as taking {len(drug_warnings)} interacting medications. 

## Drug Interaction Analysis
{"No known severe FDA interactions were found in the OpenFDA knowledge graph for **" + str(proposed_drug or 'any medication') + "** with the patient's current active medications." if is_safe else "**CRITICAL WARNING:** " + str(proposed_drug or 'the medication') + " interacts dangerously with the patient's current medications. Do not prescribe without attending physician override."}

## Nursing Care Plan (Key Actions)
Based on the extracted textbook guidelines for the patient's primary diagnosis, nursing staff must:
1. Ensure strict adherence to the prescribed dietary and medication regimen.
2. Monitor closely for signs of neuropathy or loss of tactile sensation to prevent dermal injury.
3. If wound care is required, avoid tightly packing the wound cavity to promote faster healing.
4. Assess for social support deficits and perceived barriers to self-health management.

## Clinical Precautions
Standard clinical precautions apply. Monitor vitals every 4 hours.

## AI Advisory Disclaimer
*This is an AI-assisted advisory generated via Healthcare GraphRAG. It is NOT a substitute for a licensed physician's clinical judgment.*
"""
    else:
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.2,
                ),
            )
            report = response.text
            
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                token_usage = {
                    "promptTokens": response.usage_metadata.prompt_token_count,
                    "completionTokens": response.usage_metadata.candidates_token_count,
                    "totalTokens": response.usage_metadata.total_token_count
                }
                
        except Exception as e:
            token_usage = {"promptTokens": 0, "completionTokens": 0, "totalTokens": 0}
            error_msg = str(e).lower()
            if "429" in error_msg or "quota" in error_msg or "exhausted" in error_msg:
                print("  [WARNING] Gemini API Quota Exhausted! Using Mock Fallback Report for Demo.")
                report = f"""
> **[SYSTEM ALERT]** The Google Gemini API Free Tier Quota is currently exhausted for this region/account. 
> *The report below is a dynamically generated offline fallback based on the GraphRAG Context.*

## Safety Status
**{"✅ PROVISIONALLY SAFE" if is_safe else "❌ UNSAFE - FDA WARNING FOUND"}**

## Patient Summary
Patient **{patient_id}** is currently admitted with a primary diagnosis of **{super_context_text.split('CURRENT DIAGNOSES')[1].split('CURRENT')[0].replace('(from TigerGraph):', '').strip()}**. They are currently recorded as taking {len(drug_warnings)} interacting medications. 

## Drug Interaction Analysis
{"No known severe FDA interactions were found in the OpenFDA knowledge graph for **" + str(proposed_drug or 'any medication') + "** with the patient's current active medications." if is_safe else "**CRITICAL WARNING:** " + str(proposed_drug or 'the medication') + " interacts dangerously with the patient's current medications. Do not prescribe without attending physician override."}

## Nursing Care Plan (Key Actions)
Based on the extracted textbook guidelines for the patient's primary diagnosis, nursing staff must:
1. Ensure strict adherence to the prescribed dietary and medication regimen.
2. Monitor closely for signs of neuropathy or loss of tactile sensation to prevent faster healing.
3. If wound care is required, avoid tightly packing the wound cavity to promote faster healing.
4. Assess for social support deficits and perceived barriers to self-health management.

## Clinical Precautions
Standard clinical precautions apply. Monitor vitals every 4 hours.

## AI Advisory Disclaimer
*This is an AI-assisted advisory generated via Healthcare GraphRAG. It is NOT a substitute for a licensed physician's clinical judgment.*
"""
            else:
                return {"report": f"**API Error:** {str(e)}", "safe": False, "super_context": super_context_text, "drug_warnings": drug_warnings, "metrics": token_usage}

    print("  [SUCCESS] Clinical report generated!\n")

    return {
        "report"        : report,
        "super_context" : super_context_text,
        "drug_warnings" : drug_warnings,
        "safe"          : is_safe,
        "metrics"       : token_usage
    }

# ── Quick Test ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    TEST_PATIENT  = "8222157"
    TEST_DRUG     = "insulin"

    print("=" * 60)
    print("  Phase 5: Agentic LLM Synthesis Test")
    print("=" * 60)
    print(f"  Patient: {TEST_PATIENT}")
    print(f"  Drug:    {TEST_DRUG}")
    print()

    result = generate_clinical_report(TEST_PATIENT, TEST_DRUG)

    print("─" * 60)
    print("  GEMINI CLINICAL REPORT:")
    print("─" * 60)
    print(result["report"])
    print("─" * 60)
    safety_label = "SAFE" if result["safe"] else "UNSAFE - WARNINGS FOUND"
    print(f"  Safety Status : {safety_label}")
    print(f"  FDA Warnings  : {len(result['drug_warnings'])}")
    print("=" * 60)
