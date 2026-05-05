import pandas as pd
import hashlib
from datetime import datetime
import json
import numpy as np

# Load core csv files
patients = pd.read_csv('patients.csv', nrows=5000)
encounters = pd.read_csv('encounters.csv', nrows=5000)
conditions = pd.read_csv('conditions.csv', nrows=5000)
observations = pd.read_csv('observations.csv', nrows=5000)
medications = pd.read_csv('medications.csv', nrows=5000)

# ------------------------------
# 1. Patients: PII masking & quality
# ------------------------------
patients['FIRST_MASKED'] = patients['FIRST'].apply(lambda x: hashlib.sha256(str(x).encode()).hexdigest()[:8])
patients['LAST_MASKED'] = patients['LAST'].apply(lambda x: hashlib.sha256(str(x).encode()).hexdigest()[:8])
patients['SSN_MASKED'] = patients['SSN'].apply(lambda x: 'XXX-XX-' + str(x)[-4:] if pd.notna(x) else x)

quality_report = {}
quality_report['patients_null_birthdate'] = patients['BIRTHDATE'].isna().sum()
today = datetime.now()
patients['BIRTHDATE'] = pd.to_datetime(patients['BIRTHDATE'], errors='coerce')
quality_report['patients_future_birthdate'] = (patients['BIRTHDATE'] > today).sum()

# ------------------------------
# 2. Encounters: referential integrity
# ------------------------------
valid_patient_ids = set(patients['Id'].dropna())
orphaned_encounters = encounters[~encounters['PATIENT'].isin(valid_patient_ids)]
quality_report['encounters_orphaned'] = len(orphaned_encounters)
if len(orphaned_encounters) > 0:
    orphaned_encounters.to_csv('violations_orphaned_encounters.csv', index=False)

# Date consistency
encounters['START'] = pd.to_datetime(encounters['START'])
encounters['STOP'] = pd.to_datetime(encounters['STOP'])
quality_report['encounters_invalid_dates'] = (encounters['START'] > encounters['STOP']).sum()
if quality_report['encounters_invalid_dates'] > 0:
    invalid_encounter_dates = encounters[encounters['START'] > encounters['STOP']]
    invalid_encounter_dates.to_csv('violations_encounter_invalid_dates.csv', index=False)

# ------------------------------
# 3. Conditions: link validity & date order
# ------------------------------
conditions['START'] = pd.to_datetime(conditions['START'])
conditions['STOP'] = pd.to_datetime(conditions['STOP'])
quality_report['conditions_invalid_dates'] = (conditions['START'] > conditions['STOP']).sum()
valid_encounter_ids = set(encounters['Id'].dropna())
quality_report['conditions_orphaned_encounter'] = (~conditions['ENCOUNTER'].isin(valid_encounter_ids)).sum()

# Save orphaned condition records
orphaned_conditions = conditions[~conditions['ENCOUNTER'].isin(valid_encounter_ids)]
if len(orphaned_conditions) > 0:
    orphaned_conditions.to_csv('violations_orphaned_conditions.csv', index=False)
    print(f"Saved {len(orphaned_conditions)} orphaned condition records to violations_orphaned_conditions.csv")

# ------------------------------
# 4. Observations: value range check
# ------------------------------
temp_obs = observations[observations['CODE'] == '8310-5'].copy()
if not temp_obs.empty:
    temp_obs['VALUE'] = pd.to_numeric(temp_obs['VALUE'], errors='coerce')
    quality_report['observations_temp_out_of_range'] = ((temp_obs['VALUE'] < 35) | (temp_obs['VALUE'] > 42)).sum()
    out_of_range = temp_obs[(temp_obs['VALUE'] < 35) | (temp_obs['VALUE'] > 42)]
    if len(out_of_range) > 0:
        out_of_range.to_csv('violations_temp_out_of_range.csv', index=False)
else:
    quality_report['observations_temp_out_of_range'] = 0

# Missing units
quality_report['observations_missing_units'] = observations['UNITS'].isna().sum()
missing_units_obs = observations[observations['UNITS'].isna()]
if len(missing_units_obs) > 0:
    missing_units_obs.to_csv('violations_missing_units.csv', index=False)

# ------------------------------
# 5. Medications: quantity & cost logic
# ------------------------------
quality_report['medications_zero_dispenses'] = (medications['DISPENSES'] <= 0).sum()
medications['TOTALCOST'] = pd.to_numeric(medications['TOTALCOST'], errors='coerce')
medications['BASE_COST'] = pd.to_numeric(medications['BASE_COST'], errors='coerce')
medications['DISPENSES'] = pd.to_numeric(medications['DISPENSES'], errors='coerce')
expected_cost = medications['BASE_COST'] * medications['DISPENSES']
cost_mismatch = abs(medications['TOTALCOST'] - expected_cost) > 0.01 * expected_cost
quality_report['medications_cost_mismatch'] = cost_mismatch.sum()

# Convert numpy types to Python native types
def convert_to_native(obj):
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    return obj

quality_report_native = {k: convert_to_native(v) for k, v in quality_report.items()}

print("=== Governance Violations Report ===")
for rule, count in quality_report_native.items():
    print(f"{rule}: {count}")

with open('governance_report.json', 'w') as f:
    json.dump(quality_report_native, f, indent=2)