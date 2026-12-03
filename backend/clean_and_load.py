from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "healthcare_dataset.csv"
CLEAN_PATH = ROOT / "data" / "healthcare_clean.csv"
DB_PATH = Path(__file__).resolve().parent / "healthcare.db"

df = pd.read_csv(RAW_PATH)
print("1. Rows in raw file:", len(df))

# 2. Standardize column names: "Blood Type" -> "blood_type"
df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_", regex=False)

# 3. Fix messy capitalization: "DaNnY sMitH" -> "Danny Smith"
for col in ["name", "doctor", "hospital"]:
    df[col] = df[col].astype(str).str.strip().str.title()

# 4. Remove duplicate rows (checked after fixing capitalization)
before = len(df)
df = df.drop_duplicates()
print("2. Duplicates removed:", before - len(df))

# 5. Convert date columns to real dates
df["date_of_admission"] = pd.to_datetime(df["date_of_admission"])
df["discharge_date"] = pd.to_datetime(df["discharge_date"])

# 6. New useful columns
df["length_of_stay"] = (df["discharge_date"] - df["date_of_admission"]).dt.days
df["admission_year"] = df["date_of_admission"].dt.year
df["admission_month"] = df["date_of_admission"].dt.month
df["age_group"] = pd.cut(
    df["age"],
    bins=[-1, 17, 35, 50, 65, 150],
    labels=["0-17", "18-35", "36-50", "51-65", "65+"],
).astype(str)

# 7. Round billing and remove invalid rows
df["billing_amount"] = df["billing_amount"].round(2)
bad_bill = df["billing_amount"] < 0
bad_stay = df["length_of_stay"] < 0
print("3. Negative billing rows removed:", int(bad_bill.sum()))
print("4. Negative stay rows removed:", int(bad_stay.sum()))
df = df[~bad_bill & ~bad_stay]

# 8. Add a unique id for each admission
df = df.reset_index(drop=True)
df.insert(0, "id", df.index + 1)

print("5. Final clean rows:", len(df))
print("   Missing values left:", int(df.isnull().sum().sum()))

# Save the clean CSV
df.to_csv(CLEAN_PATH, index=False)

# Load into the database (dates stored as text YYYY-MM-DD)
db_df = df.copy()
db_df["date_of_admission"] = db_df["date_of_admission"].dt.strftime("%Y-%m-%d")
db_df["discharge_date"] = db_df["discharge_date"].dt.strftime("%Y-%m-%d")

engine = create_engine(f"sqlite:///{DB_PATH}")
db_df.to_sql("admissions", engine, if_exists="replace", index=False)

# Indexes make filtering and charts faster
with engine.begin() as conn:
    conn.execute(text("CREATE INDEX IF NOT EXISTS idx_cond ON admissions(medical_condition)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS idx_year ON admissions(admission_year)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS idx_hosp ON admissions(hospital)"))

print()
print("Loaded", len(db_df), "rows into table 'admissions' in", DB_PATH.name)

# Quick test queries
print()
print(pd.read_sql(
    "SELECT medical_condition, COUNT(*) AS cases, "
    "ROUND(AVG(billing_amount),0) AS avg_bill, "
    "ROUND(AVG(length_of_stay),1) AS avg_stay "
    "FROM admissions GROUP BY medical_condition ORDER BY cases DESC",
    engine,
))
print()
print(pd.read_sql(
    "SELECT admission_year, COUNT(*) AS admissions "
    "FROM admissions GROUP BY admission_year ORDER BY admission_year",
    engine,
))