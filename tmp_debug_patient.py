import os
import pandas as pd

base = r'c:\Users\arnav\Downloads\healthcare-react-test'
df = pd.read_csv(os.path.join(base, 'data', 'raw', 'diabetic_data.csv'), dtype=str)
inter = pd.read_csv(os.path.join(base, 'data', 'raw', 'drug_interactions_openfda.csv'), dtype=str)
med_cols = ['metformin','repaglinide','glimepiride','glipizide','glyburide','pioglitazone','rosiglitazone','insulin']

for _, row in df.iterrows():
    meds = [c for c in med_cols if str(row.get(c, 'No')).lower() != 'no']
    if 'insulin' in meds and len(meds) > 1:
        print('patient', row['patient_nbr'], 'meds', meds)
        break
