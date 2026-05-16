import os
import sys

# Add src to python path so imports work correctly
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(BASE_DIR)

from src.graphrag.router import route_query
from src.graphrag.retriever import retrieve_super_context, retrieve_general_super_context
from src.graphrag.generator import generate_clinical_report
from src.api.server import generate_gemini_response

def interactive_chat():
    print("=" * 70)
    print(" 🏥 GraphRAG Interactive Terminal Test ")
    print(" Type your question below (or type 'quit' to exit)")
    print("=" * 70)

    while True:
        try:
            print()
            query = input("Ask a medical question: ")
            if query.lower() in ["quit", "exit", "q"]:
                print("Exiting...")
                break
            
            if not query.strip():
                continue

            print("\n  [1/3] Routing your question...")
            route_data = route_query(query)
            pathway = route_data["pathway"]
            patient_id = route_data["patient_id"]
            disease = route_data["disease"]
            proposed_drug = route_data["proposed_drug"]

            print(f"  [2/3] Querying TigerGraph Cloud (Pathway: {pathway.upper()})...")
            
            if pathway == "patient":
                graph_context = retrieve_super_context(patient_id, proposed_drug)
                print("  [3/3] Generating final clinical report with Gemini...")
                report = generate_clinical_report(patient_id, proposed_drug)
                final_answer = report["report"]

            else:
                graph_context = retrieve_general_super_context(disease, proposed_drug)
                print("  [3/3] Generating final clinical report with Gemini...")
                
                super_context_text = graph_context["super_context_text"]
                prompt = f"""
Below is the complete clinical graph data retrieved from the Medical Knowledge Graph.
A physician is asking: **"{query}"**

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
                final_answer = generate_gemini_response(
                    prompt,
                    system_instruction="You are a Senior Clinical Advisor AI. Base ALL decisions ONLY on the data provided."
                )

            print("\n" + "=" * 70)
            print(" 🤖 FINAL GraphRAG ANSWER:")
            print("=" * 70)
            print(final_answer)
            print("=" * 70)

        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\n[ERROR] {e}")


if __name__ == "__main__":
    interactive_chat()
