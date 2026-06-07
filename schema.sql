-- Healthcare Operations Schema for SQLite
-- Disables constraints first for clean creation, then re-enables
PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS admissions;
DROP TABLE IF EXISTS doctors;

PRAGMA foreign_keys = ON;

-- Doctors Table
CREATE TABLE doctors (
    doctor_license TEXT PRIMARY KEY,
    doctor_name TEXT NOT NULL,
    doctor_type TEXT CHECK(doctor_type IN ('Consultant', 'GP', 'Specialist')) NOT NULL,
    doctor_status TEXT CHECK(doctor_status IN ('Active', 'Inactive')) NOT NULL
);

-- Admissions / Patient Case Records Table
CREATE TABLE admissions (
    admission_id INTEGER PRIMARY KEY AUTOINCREMENT,
    month_date TEXT NOT NULL, -- Format YYYY-MM-DD
    case_no INTEGER NOT NULL,
    dob INTEGER NOT NULL CHECK(dob BETWEEN 1900 AND 2026),
    nationality TEXT NOT NULL,
    gender TEXT CHECK(gender IN ('M', 'F')) NOT NULL,
    doctor_license TEXT NOT NULL,
    cmi_value REAL CHECK(cmi_value >= 0),
    specialty TEXT NOT NULL,
    insurance_payer TEXT NOT NULL,
    insurance_plan_name TEXT,
    payer_mix TEXT NOT NULL,
    case_type TEXT CHECK(case_type IN ('OP', 'IP', 'DC')) NOT NULL,
    los INTEGER NOT NULL CHECK(los >= 0),
    severity INTEGER CHECK(severity BETWEEN 1 AND 3) NOT NULL,
    surgical_mix TEXT CHECK(surgical_mix IN ('Medical', 'Surgery')) NOT NULL,
    discharge_time TEXT,
    discharge_before_12pm TEXT CHECK(discharge_before_12pm IN ('Yes', 'No') OR discharge_before_12pm IS NULL),
    revenue REAL NOT NULL CHECK(revenue >= 0),
    FOREIGN KEY (doctor_license) REFERENCES doctors(doctor_license) ON DELETE RESTRICT
);
