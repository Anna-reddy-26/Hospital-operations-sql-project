import os
import sqlite3
import pandas as pd

CSV_PATH = "dummy_hospital_generated.xlxs.csv"
DB_PATH = "healthcare.db"
SCHEMA_PATH = "schema.sql"

def parse_date(date_str):
    """Parses DD-MM-YYYY to YYYY-MM-DD for SQLite compatibility."""
    if not isinstance(date_str, str):
        return None
    parts = date_str.split('-')
    if len(parts) == 3:
        # Expected: DD-MM-YYYY
        return f"{parts[2]}-{parts[1]}-{parts[0]}"
    return None

def main():
    print("--- Starting Healthcare Data Ingestion ---")
    
    # 1. Check if files exist
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"Error: Could not find CSV file at {CSV_PATH}")
    if not os.path.exists(SCHEMA_PATH):
        raise FileNotFoundError(f"Error: Could not find Schema file at {SCHEMA_PATH}")
    
    # 2. Read CSV file
    print(f"Reading dataset: {CSV_PATH}...")
    df = pd.read_csv(CSV_PATH)
    print(f"Dataset loaded successfully with {len(df)} rows.")

    # 3. Connect to SQLite and initialize schema
    print(f"Connecting to database: {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("Initializing database schema from schema.sql...")
    with open(SCHEMA_PATH, 'r') as f:
        schema_sql = f.read()
    cursor.executescript(schema_sql)
    conn.commit()
    print("Schema initialized successfully.")

    # 4. Extract and Ingest Doctor Metadata
    print("Extracting and normalizing doctor records...")
    # Select unique doctors based on License
    doctors_df = df[['DoctorLicense', 'DoctorName', 'Doctor Type', 'Doctor Status']].drop_duplicates(subset=['DoctorLicense'])
    
    doctor_records = []
    for _, row in doctors_df.iterrows():
        doctor_records.append((
            row['DoctorLicense'],
            row['DoctorName'],
            row['Doctor Type'],
            row['Doctor Status']
        ))
        
    print(f"Ingesting {len(doctor_records)} doctor profiles into 'doctors' table...")
    cursor.executemany(
        """
        INSERT INTO doctors (doctor_license, doctor_name, doctor_type, doctor_status)
        VALUES (?, ?, ?, ?)
        """,
        doctor_records
    )
    conn.commit()
    
    # 5. Extract and Ingest Admission Records
    print("Parsing and normalising admission records...")
    admission_records = []
    for _, row in df.iterrows():
        # Format month_date
        month_date = parse_date(row['Month'])
        
        # Handle nan values in columns that allow NULLs
        insurance_plan = row['InsurancePlanName'] if pd.notna(row['InsurancePlanName']) else None
        discharge_time = row['Discharge Time'] if pd.notna(row['Discharge Time']) else None
        discharge_before_12 = row['Discharge Before 12PM'] if pd.notna(row['Discharge Before 12PM']) else None
        cmi_val = float(row['CMI Value']) if pd.notna(row['CMI Value']) else None
        
        admission_records.append((
            month_date,
            int(row['Case_No']),
            int(row['DOB']),
            row['Nationality'],
            row['Gender'],
            row['DoctorLicense'],
            cmi_val,
            row['Specialty'],
            row['Insurance/Payer'],
            insurance_plan,
            row['Payer Mix'],
            row['Case type'],
            int(row['LOS']),
            int(row['Severity']),
            row['Surgical Mix'],
            discharge_time,
            discharge_before_12,
            float(row['Revenue'])
        ))
        
    print(f"Ingesting {len(admission_records)} admission cases into 'admissions' table...")
    cursor.executemany(
        """
        INSERT INTO admissions (
            month_date, case_no, dob, nationality, gender, doctor_license,
            cmi_value, specialty, insurance_payer, insurance_plan_name,
            payer_mix, case_type, los, severity, surgical_mix,
            discharge_time, discharge_before_12pm, revenue
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        admission_records
    )
    conn.commit()
    
    # 6. Verify ingestion
    cursor.execute("SELECT COUNT(*) FROM doctors")
    doc_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM admissions")
    adm_count = cursor.fetchone()[0]
    
    print("\n--- Ingestion Summary ---")
    print(f"Doctors table: {doc_count} rows inserted.")
    print(f"Admissions table: {adm_count} rows inserted.")
    print("Database is ready and constraints are active.")
    
    conn.close()

if __name__ == "__main__":
    main()
