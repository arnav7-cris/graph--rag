"""
Phase 6: User Interface (Streamlit)
=====================================
The final interactive dashboard for the Healthcare GraphRAG.
Allows doctors to input a Patient ID and a proposed drug, and instantly
visualize the Graph Database multi-hop traversal and the Gemini AI clinical report.
"""

import sys
import os
import streamlit as st
import pyTigerGraph as tg
from pyvis.network import Network
import streamlit.components.v1 as components

# ── Add src to path so we can import generator ─────────────────────────────────
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from graphrag.generator import generate_clinical_report

# ── Page Configuration ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Healthcare GraphRAG Copilot",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for dark theme and premium feel
st.markdown("""
<style>
    .stApp {
        background-color: #0E1117;
    }
    .main-header {
        color: #4CAF50;
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        letter-spacing: -1px;
    }
    .sub-header {
        color: #A0AEC0;
        font-family: 'Inter', sans-serif;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #4CAF50;
        color: white;
        border-radius: 8px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #45a049;
        transform: translateY(-2px);
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
    }
    .report-box {
        background-color: #1E2329;
        padding: 25px;
        border-radius: 12px;
        border-left: 5px solid #4CAF50;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .report-box-unsafe {
        border-left: 5px solid #FF5252;
    }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/8/8e/TigerGraph_logo.png/800px-TigerGraph_logo.png", width=150)
    st.title("Clinical Input")
    st.markdown("Enter patient details to run multi-hop GraphRAG analysis.")
    
    patient_id = st.text_input("Patient ID Number", value="8222157")
    proposed_drug = st.text_input("Proposed Medication", value="insulin")
    
    st.markdown("---")
    st.markdown("**Available Test IDs:**")
    st.code("8222157\n55629189\n86047875\n82442376\n42519267")
    
    run_analysis = st.button("🚀 Run GraphRAG Analysis", type="primary")

# ── Helper: PyVis Graph Generator ──────────────────────────────────────────────
def build_pyvis_graph(patient_id: str, context: dict):
    """Dynamically builds a PyVis interactive network graph based on context."""
    net = Network(height="500px", width="100%", bgcolor="#0E1117", font_color="white", directed=True)
    
    # 1. Add Patient Node
    net.add_node(patient_id, label=f"Patient\n{patient_id}", color="#1E88E5", size=35)
    
    # 2. Add Disease Nodes
    diseases = context.get("diseases", [])
    for d in diseases:
        net.add_node(d, label=f"Diagnosis\n{d}", color="#FB8C00", size=30)
        net.add_edge(patient_id, d, label="HAS_DIAGNOSIS", color="#A0AEC0")
        
        # 3. Add Nursing Plan Nodes
        plans = context.get("nursing_plans", [])
        for i, plan in enumerate(plans):
            short_plan = plan[:20] + "..." if len(plan) > 20 else plan
            plan_id = f"plan_{i}"
            net.add_node(plan_id, label=f"NursingPlan\n{short_plan}", color="#8D6E63", size=20)
            net.add_edge(d, plan_id, label="HAS_NURSING_PLAN", color="#A0AEC0")

    # 4. Add Proposed Drug Node
    if proposed_drug:
        net.add_node(proposed_drug, label=f"Proposed Drug\n{proposed_drug}", color="#43A047", size=30)
        
        # If there are drug warnings, connect them
        warnings = context.get("drug_warnings", [])
        for i, w in enumerate(warnings):
            warn_id = f"warning_{i}"
            net.add_node(warn_id, label=f"FDA Warning\n{w['drug2']}", color="#E53935", size=25)
            net.add_edge(proposed_drug, warn_id, label="INTERACTS_WITH", color="#E53935", dashes=True)

    net.set_options("""
    var options = {
      "physics": {
        "forceAtlas2Based": {
          "gravitationalConstant": -100,
          "springLength": 100
        },
        "minVelocity": 0.75,
        "solver": "forceAtlas2Based"
      }
    }
    """)
    return net

# ── Main UI Area ───────────────────────────────────────────────────────────────
st.markdown('<h1 class="main-header">🧬 Healthcare GraphRAG Copilot</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Multi-hop clinical decision support powered by TigerGraph Cloud and Google Gemini AI.</p>', unsafe_allow_html=True)

if not run_analysis:
    # Landing page stats
    st.markdown("### System Knowledge Base")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Patient Records", "61,502")
    col2.metric("Clinical Diseases", "72")
    col3.metric("FDA Interactions", "Active")
    col4.metric("Textbook Plans", "3,664")
    
    st.info("👈 Enter a Patient ID in the sidebar and click **Run GraphRAG Analysis** to begin.")
else:
    with st.spinner("🤖 Traversing Graph & Synthesizing Report..."):
        # 1. Run full Generator (Phase 4 + 5)
        result = generate_clinical_report(patient_id, proposed_drug)
        
    if "error" in result.get("report", "").lower():
        st.error(result["report"])
    else:
        # Create tabs
        tab1, tab2, tab3 = st.tabs(["📄 AI Clinical Report", "🕸️ Live Graph Visualization", "🔍 Raw Graph Super-Context"])
        
        # ── TAB 1: Gemini Report ──
        with tab1:
            safe = result.get("safe", False)
            box_class = "report-box" if safe else "report-box report-box-unsafe"
            
            st.markdown(f'<div class="{box_class}">', unsafe_allow_html=True)
            st.markdown(result["report"])
            st.markdown('</div>', unsafe_allow_html=True)
            
        # ── TAB 2: PyVis Interactive Graph ──
        with tab2:
            st.markdown("### Live Graph Traversal Path")
            st.markdown("Interact with the nodes below to see the exact hops the system took to gather this patient's data.")
            
            # Re-fetch context dict directly for UI rendering (since generator only returns text)
            from graphrag.retriever import retrieve_super_context
            context_dict = retrieve_super_context(patient_id, proposed_drug)
            
            # Build and render network
            net = build_pyvis_graph(patient_id, context_dict)
            graph_html = "graph.html"
            net.save_graph(graph_html)
            
            with open(graph_html, "r", encoding="utf-8") as f:
                html_content = f.read()
            components.html(html_content, height=520)
            
        # ── TAB 3: Raw Context ──
        with tab3:
            st.markdown("### Super-Context Extracted from TigerGraph")
            st.markdown("This is the raw, structured string that was handed to Gemini.")
            st.text_area("Super-Context", result["super_context"], height=400)
