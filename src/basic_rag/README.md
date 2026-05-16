# Basic RAG — Healthcare Pipeline

A standalone, modular Retrieval-Augmented Generation (RAG) pipeline for healthcare Q&A.

Built as a **baseline comparison** against the GraphRAG system for the TigerGraph GraphRAG Inference Hackathon.

---

## File Structure

```
src/basic_rag/
├── data_loaders.py   # Load CSVs and Markdown files into Langchain Documents
├── chunker.py        # Split documents into 1000-char chunks (200 overlap)
├── embedder.py       # Initialize HuggingFace all-MiniLM-L6-v2 embeddings
├── vector_store.py   # Build, save, and load the Chroma vector database
├── pipeline.py       # Orchestrator — run this ONCE to build the database
├── query.py          # Retrieval + Groq LLM generation — run this to ask questions
└── requirements.txt  # Python dependencies
```

---

## Data Files Required

Place these files in `data/raw/` relative to the project root:

| File | Description |
|---|---|
| `diabetic_data.csv` | Main diabetic patient records |
| `drug_interactions_openfda.csv` | FDA drug interaction data |
| `symptom_precaution.csv` | Symptom to precaution mappings |
| `dataset.csv` | Additional dataset |
| `parsed_nursing_plan.md` | Parsed nursing care plan guidelines (4MB) |

---

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set up your `.env` File
Create a `config/.env` file in the project root with your Groq API key:
```env
GROQ_API_KEY=your_groq_api_key_here
```
Get a free Groq key at: https://console.groq.com

---

## Usage

### Step 1: Build the Database (Run ONCE)
```bash
cd src/basic_rag
python pipeline.py
```
This will read all data files, chunk them, embed them, and save the Chroma DB to `chroma_db/`. This may take **2-5 minutes** on the first run.

### Step 2: Ask Questions (Interactive CLI)
```bash
python query.py
```
You can now type any medical question and get an answer based on the healthcare data.

**Example questions:**
- `What are the precautions for a diabetic patient?`
- `Is insulin safe to take with metformin?`
- `What is the nursing plan for respiratory infections?`
- `What symptoms are associated with high blood pressure?`

---

## How It Works

1. **Load** → All CSV/Markdown files are loaded row-by-row
2. **Chunk** → Text is split into 1000-character pieces
3. **Embed** → Each chunk is converted to a vector using `all-MiniLM-L6-v2`
4. **Store** → Vectors are saved in a local Chroma DB
5. **Retrieve** → Top 5 most relevant chunks are fetched for each query
6. **Generate** → Chunks + query are sent to Groq (llama-3.3-70b-versatile) for the final answer

---

## Integration with FastAPI (For teammates)

To plug into a FastAPI server, simply import the main function:

```python
from src.basic_rag.query import generate_basic_rag_report

result = generate_basic_rag_report("Is insulin safe for a diabetic patient?")
print(result["response"])
print(result["metrics"])  # promptTokens, completionTokens, totalTokens, responseTime
```
