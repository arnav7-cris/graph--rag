"""
Phase 2: Unstructured Data Extraction
======================================
Reads the parsed_nursing_plan.md file and extracts:
  - Disease / Condition name
  - Nursing Diagnoses (care plan items) for each disease

Output: data/processed/nursing_plans.csv
"""

import re
import csv
import os

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_FILE  = os.path.join(BASE_DIR, "data", "raw", "parsed_nursing_plan.md")
OUTPUT_FILE = os.path.join(BASE_DIR, "data", "processed", "nursing_plans.csv")

# ── Disease names that overlap with our Kaggle dataset ─────────────────────────
# We only extract care plans for diseases that will actually exist as nodes in
# our TigerGraph graph.  This keeps the graph focused and relevant.
TARGET_DISEASES = [
    "Hypertension",
    "Heart Failure",
    "Acute Coronary Syndrome",
    "Myocardial Infarction",
    "Dysrhythmias",
    "Thrombophlebitis",
    "Chronic Obstructive Pulmonary Disease",
    "COPD",
    "Pneumonia",
    "Tuberculosis",
    "Seizure",
    "Cerebrovascular Accident",
    "Stroke",
    "Multiple Sclerosis",
    "Inflammatory Bowel Disease",
    "Ulcerative Colitis",
    "Crohn's Disease",
    "Diabetes Mellitus",
    "Diabetes",
    "Diabetic Ketoacidosis",
    "Hyperthyroidism",
    "Hepatitis",
    "Cirrhosis",
    "Pancreatitis",
    "Anemia",
    "Sickle Cell",
    "Leukemia",
    "Acute Kidney Injury",
    "Renal Failure",
    "Sepsis",
    "HIV",
    "AIDS",
    "Rheumatoid Arthritis",
    "Alzheimer",
    "Dementia",
    "Cancer",
]

def normalize(text):
    """Lowercase and strip for matching."""
    return text.lower().strip()

def find_disease_in_line(line):
    """Return the matched target disease name if this line is a disease header."""
    clean = re.sub(r'\*+', '', line).strip()  # remove bold markers
    for disease in TARGET_DISEASES:
        if normalize(disease) in normalize(clean):
            # Only treat it as a header if it looks like a heading line
            if clean.startswith('#') or clean.startswith('-') or clean.startswith('**') or '###' in line:
                return disease
    return None

def extract_nursing_diagnoses(lines, start_idx):
    """
    From start_idx, collect bullet-point nursing diagnoses
    until the next section/disease header is hit.
    Returns a list of diagnosis strings.
    """
    diagnoses = []
    for i in range(start_idx, min(start_idx + 60, len(lines))):
        line = lines[i].strip()
        # Stop at section breaks or new chapter/section headers
        if '---SECTION BREAK---' in line:
            break
        if re.match(r'^#{1,3} ', line) and i != start_idx:
            break
        if line.startswith('## CHAPTER') or line.startswith('# CHAPTER'):
            break
        # Capture bullet-point nursing diagnoses
        if line.startswith('- **') and '**' in line:
            # Extract the text between ** markers
            diagnosis = re.sub(r'\*+', '', line).strip().lstrip('- ').strip()
            if diagnosis and len(diagnosis) > 3:
                diagnoses.append(diagnosis)
    return diagnoses

def run():
    print("=" * 60)
    print("  Phase 2: Nursing Plan MD Extractor")
    print("=" * 60)
    print(f"  Input : {INPUT_FILE}")
    print(f"  Output: {OUTPUT_FILE}")
    print()

    with open(INPUT_FILE, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

    print(f"  Loaded {len(lines):,} lines from MD file.")
    print("  Scanning for disease sections...\n")

    results = []
    i = 0
    while i < len(lines):
        line = lines[i]
        matched_disease = find_disease_in_line(line)
        if matched_disease:
            # Clean up the disease name from the heading
            raw_name = re.sub(r'[#\*\-]', '', line).strip()
            raw_name = re.sub(r'\s+', ' ', raw_name).strip()
            # Keep it short: max 80 chars
            if len(raw_name) > 80:
                raw_name = raw_name[:80]

            diagnoses = extract_nursing_diagnoses(lines, i + 1)
            if diagnoses:
                safe_name = raw_name.encode('ascii', errors='replace').decode('ascii')
                print(f"  [FOUND] {safe_name} --> {len(diagnoses)} nursing diagnoses")
                for diag in diagnoses:
                    results.append({
                        "disease_name": matched_disease,        # normalized label for graph edges
                        "condition_full_name": raw_name,        # human-readable name
                        "nursing_diagnosis": diag,             # the care plan item
                        "source": "Nursing Care Plans, Ed. 9"
                    })
        i += 1

    print(f"\n  Total records extracted: {len(results)}")

    # Write CSV
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["disease_name", "condition_full_name", "nursing_diagnosis", "source"])
        writer.writeheader()
        writer.writerows(results)

    print(f"\n  [SUCCESS] Saved to: {OUTPUT_FILE}")
    print("=" * 60)

if __name__ == "__main__":
    run()
