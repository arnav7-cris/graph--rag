import os
import pandas as pd

base = r'c:\Users\arnav\Downloads\healthcare-react-test'
_df = pd.read_csv(os.path.join(base, 'data', 'raw', 'diabetic_data.csv'), dtype=str)
_inter = pd.read_csv(os.path.join(base, 'data', 'raw', 'drug_interactions_openfda.csv'), dtype=str)
med_cols = ['metformin','repaglinide','glimepiride','glipizide','glyburide','pioglitazone','rosiglitazone','insulin']

result = None
for _, row in _df.iterrows():
    meds = [c for c in med_cols if str(row.get(c, 'No')).lower() != 'no']
    if not meds:
        continue
    for _, r2 in _inter.iterrows():
        if any(d.lower() in str(r2['drug1']).lower() or d.lower() in str(r2['drug2']).lower() for d in meds):
            for d in meds:
                for m in meds:
                    if m.lower() != d.lower() and ((m.lower() in str(r2['drug1']).lower()) or (m.lower() in str(r2['drug2']).lower())):
                        result = (row['patient_nbr'], meds, r2['drug1'], r2['drug2'], d)
                        break
                if result:
                    break
        if result:
            break
    if result:
        break

print(result)
