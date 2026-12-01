import json
import numpy as np
import pandas as pd

# ---------- Feeds ----------
feed_a = '''
{"lab": "LabA", "results": [
 {"order_id": "O-1001", "patient_ref": "P001", "collected": "2024-01-15T07:30:00", "resulted": "2024-01-15T08:50:00",
  "tests": [{"code": "2345-7", "value": "105", "unit": "mg/dL", "status": "final"},
            {"code": "2160-0", "value": "0.9", "unit": "mg/dL", "status": "final"},
            {"code": "718-7", "value": "13.5", "unit": "g/dL", "status": "final"}]},
 {"order_id": "O-1002", "patient_ref": "P002", "collected": "2024-01-15T08:00:00", "resulted": "2024-01-15T09:10:00",
  "tests": [{"code": "2345-7", "value": "182", "unit": "mg/dL", "status": "final"},
            {"code": "2823-3", "value": "4.2", "unit": "mmol/L", "status": "final"},
            {"code": "2160-0", "value": "1.8", "unit": "mg/dL", "status": "final"}]},
 {"order_id": "O-1003", "patient_ref": "P003", "collected": "2024-01-15T08:15:00", "resulted": "2024-01-15T13:45:00",
  "tests": [{"code": "2345-7", "value": "35", "unit": "mg/dL", "status": "final"},
            {"code": "718-7", "value": "6.5", "unit": "g/dL", "status": "final"}]},
 {"order_id": "O-1004", "patient_ref": "P004", "collected": "2024-01-15T09:00:00", "resulted": "2024-01-15T10:00:00",
  "tests": [{"code": "2823-3", "value": "HEMOLYZED", "unit": "mmol/L", "status": "final"},
            {"code": "2345-7", "value": "95", "unit": "mg/dL", "status": "final"}]},
 {"order_id": "O-1005", "patient_ref": "P005", "collected": "2024-01-15T09:30:00", "resulted": "2024-01-15T10:30:00",
  "tests": [{"code": "718-7", "value": null, "unit": "g/dL", "status": "cancelled"}]},
 {"order_id": "O-1001", "patient_ref": "P001", "collected": "2024-01-15T07:30:00", "resulted": "2024-01-15T08:50:00",
  "tests": [{"code": "2345-7", "value": "105", "unit": "mg/dL", "status": "final"},
            {"code": "2160-0", "value": "0.9", "unit": "mg/dL", "status": "final"},
            {"code": "718-7", "value": "13.5", "unit": "g/dL", "status": "final"}]},
 {"order_id": "O-1002", "patient_ref": "P002", "collected": "2024-01-15T08:00:00", "resulted": "2024-01-15T11:00:00",
  "tests": [{"code": "2160-0", "value": "1.2", "unit": "mg/dL", "status": "corrected"}]}
]}
'''

feed_b = '''
[
 {"sample_id": "S-77", "patient": "P006", "collected": "2024-01-15 07:45:00", "reported": "2024-01-15 09:15:00", "loinc": "2345-7", "result": "5.4", "units": "mmol/L", "state": "F"},
 {"sample_id": "S-77", "patient": "P006", "collected": "2024-01-15 07:45:00", "reported": "2024-01-15 09:15:00", "loinc": "2160-0", "result": "75", "units": "umol/L", "state": "F"},
 {"sample_id": "S-78", "patient": "P007", "collected": "2024-01-15 08:10:00", "reported": "2024-01-15 09:20:00", "loinc": "2345-7", "result": "11.2", "units": "mmol/L", "state": "F"},
 {"sample_id": "S-78", "patient": "P007", "collected": "2024-01-15 08:10:00", "reported": "2024-01-15 09:20:00", "loinc": "718-7", "result": "105", "units": "g/L", "state": "F"},
 {"sample_id": "S-79", "patient": "P008", "collected": "2024-01-15 08:00:00", "reported": "2024-01-15 09:00:00", "loinc": "2823-3", "result": "6.8", "units": "mmol/L", "state": "P"},
 {"sample_id": "S-80", "patient": "P009", "collected": "2024-01-15 08:30:00", "reported": "2024-01-15 09:45:00", "loinc": "2160-0", "result": ">1000", "units": "umol/L", "state": "F"}
]
'''

# ---------- Reference data ----------
ref = pd.DataFrame([
    {"loinc": "2345-7", "test": "Glucose",    "unit": "mg/dL",  "low": 70,   "high": 140,  "crit_low": 40,     "crit_high": 500},
    {"loinc": "2160-0", "test": "Creatinine", "unit": "mg/dL",  "low": 0.6,  "high": 1.3,  "crit_low": np.nan, "crit_high": np.nan},
    {"loinc": "718-7",  "test": "Hemoglobin", "unit": "g/dL",   "low": 12.0, "high": 17.5, "crit_low": 7.0,    "crit_high": np.nan},
    {"loinc": "2823-3", "test": "Potassium",  "unit": "mmol/L", "low": 3.5,  "high": 5.1,  "crit_low": 2.5,    "crit_high": 6.5},
])

conversion = {
    ("2345-7", "mmol/L"): 18.016,
    ("2160-0", "umol/L"): 1 / 88.4,
    ("718-7", "g/L"): 0.1,
}
state_map = {"F": "final", "P": "preliminary", "C": "corrected", "X": "cancelled"}


# ---------- Helper functions ----------
def parse_value(text):
    if text is None:
        return np.nan, ""
    text = str(text).strip()
    qualifier = ""
    if text.startswith("<") or text.startswith(">"):
        qualifier = text[0]
        text = text[1:]
    try:
        return float(text), qualifier
    except ValueError:
        return np.nan, ""


def get_factor(row):
    if row["raw_unit"] == row["unit"]:
        return 1.0
    return conversion.get((row["loinc"], row["raw_unit"]), np.nan)


def flag(row):
    v = row["value_std"]
    if pd.isnull(v):
        return "NO VALUE"
    if pd.notnull(row["crit_low"]) and v < row["crit_low"]:
        return "CRITICAL LOW"
    elif pd.notnull(row["crit_high"]) and v > row["crit_high"]:
        return "CRITICAL HIGH"
    elif v < row["low"]:
        return "LOW"
    elif v > row["high"]:
        return "HIGH"
    else:
        return "NORMAL"


# ---------- 1. Flatten both feeds ----------
a = json.loads(feed_a)
rows = []
for order in a["results"]:
    for test in order["tests"]:
        rows.append({
            "lab": a["lab"], "order_id": order["order_id"], "patient_id": order["patient_ref"],
            "collected": pd.to_datetime(order["collected"]), "resulted": pd.to_datetime(order["resulted"]),
            "loinc": test["code"], "raw_value": test["value"], "raw_unit": test["unit"],
            "status": test["status"],
        })

for r in json.loads(feed_b):
    rows.append({
        "lab": "LabB", "order_id": r["sample_id"], "patient_id": r["patient"],
        "collected": pd.to_datetime(r["collected"]), "resulted": pd.to_datetime(r["reported"]),
        "loinc": r["loinc"], "raw_value": r["result"], "raw_unit": r["units"],
        "status": state_map[r["state"]],
    })

df = pd.DataFrame(rows)
received = len(df)

# ---------- 2. Clean: cancelled, duplicates, superseded ----------
df = df[df["status"] != "cancelled"]
after_cancel = len(df)
df = df.drop_duplicates()
after_dupes = len(df)
df = df.sort_values("resulted")
df = df.groupby(["lab", "order_id", "loinc"]).tail(1).copy()

print(f"Received {received} | cancelled {received - after_cancel} | "
      f"duplicates {after_cancel - after_dupes} | superseded {after_dupes - len(df)} | kept {len(df)}")

# ---------- 3. Parse values, standardize units, flag ----------
parsed = df["raw_value"].apply(parse_value)
df["value"] = parsed.apply(lambda pair: pair[0])
df["qualifier"] = parsed.apply(lambda pair: pair[1])

df = pd.merge(df, ref, on="loinc", how="left")
df["factor"] = df.apply(get_factor, axis=1)
df["value_std"] = (df["value"] * df["factor"]).round(2)
df["flag"] = df.apply(flag, axis=1)

print("\nFLAG SUMMARY")
print(df["flag"].value_counts())

print("\nCRITICAL RESULTS")
alerts = df[df["flag"].isin(["CRITICAL LOW", "CRITICAL HIGH"])]
print(alerts[["lab", "patient_id", "test", "value_std", "unit", "flag", "status"]])

print("\nRESULTS NEEDING A RE-COLLECT (no usable value)")
print(df[df["flag"] == "NO VALUE"][["lab", "patient_id", "test", "raw_value"]])

# ---------- 4. Turnaround time ----------
timing = df[df["status"] != "corrected"].copy()
timing["tat_min"] = (timing["resulted"] - timing["collected"]).dt.total_seconds() / 60
per_order = timing.groupby(["lab", "order_id"])["tat_min"].max().reset_index()

print("\nTURNAROUND TIME (minutes)")
print(per_order.groupby("lab")["tat_min"].agg(["count", "mean", "max"]).round(1))
print("Slow orders (over 4 hours):")
print(per_order[per_order["tat_min"] > 240])

# ---------- 5. Wide view and export ----------
print("\nPATIENT VIEW (standard units)")
print(df.pivot_table(index="patient_id", columns="test", values="value_std"))

df.to_csv("lab_results_clean.csv", index=False)