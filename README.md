# Healthcare Operations & Financial Analysis SQL Project

Welcome to the **Healthcare Operations & Financial Analysis** project. This repository showcases a complete, end-to-end data engineering and analytics pipeline designed to optimize hospital operations, track doctor workloads, evaluate patient demographic metrics, and analyze billing patterns. 

Rather than using a flat, unstructured dataset, this project designs a **normalized relational database (SQLite)** and executes **advanced SQL queries** featuring CTEs, Window Functions, and conditional aggregations. A Python pipeline is used to load data and render publication-quality visualizations.

---

## 🚀 Key Features

* **Relational Database Design**: Data normalization separating Doctor metadata and Patient Admissions with strict data integrity rules (DDL constraints, Primary/Foreign Keys).
* **Advanced SQL Analytics**: Comprehensive SQL suite leveraging `RANK()`, `LAG()`, `ROW_NUMBER()`, Common Table Expressions (CTEs), and date parsing functions.
* **Automated Data Pipeline**: Python script (`load_data.py`) to clean, parse, and ingest raw CSV records into the SQLite engine.
* **Visualization Dashboard**: Execution script (`run_analysis.py`) that outputs formatting tables directly to the console and generates visual charts (`matplotlib`/`seaborn`) saved as portfolio-ready assets.

---

## 📂 Project Structure

```text
├── dummy_hospital_generated.xlxs.csv   # Raw, high-quality hospital dataset
├── schema.sql                         # Database DDL schema (Table structures & constraints)
├── load_data.py                       # Python ingestion & normalization ETL script
├── queries.sql                        # Advanced SQL analytics queries
├── run_analysis.py                    # Query runner & visualization generator script
├── README.md                          # Comprehensive project documentation
└── plots/                             # Generated analytical charts (Output folder)
    ├── doctor_performance.png
    ├── monthly_revenue_trend.png
    └── severity_insights.png
```

---

## 📊 Database Schema & Normalization

The raw dataset has been normalized into two relational tables to enforce data integrity, eliminate redundancy, and optimize query performance:

```mermaid
erDiagram
    doctors {
        text doctor_license PK "Unique Identifier"
        text doctor_name "Doctor Full Name"
        text doctor_type "Specialty Level (Consultant, GP, Specialist)"
        text doctor_status "Activity Status (Active, Inactive)"
    }
    admissions {
        integer admission_id PK "Auto-Increment Key"
        text month_date "Formatted Date (YYYY-MM-DD)"
        integer case_no "Patient Case Number"
        integer dob "Year of Birth"
        text nationality "Patient Country of Origin"
        text gender "M / F"
        text doctor_license FK "Referencing doctors"
        real cmi_value "Case Mix Index (Complexity)"
        text specialty "Clinical Department"
        text insurance_payer "Insurance Company"
        text insurance_plan_name "Plan Type (Basic, Premium, etc.)"
        text payer_mix "Payment Mix Type"
        text case_type "Visit Type (IP, OP, DC)"
        integer los "Length of Stay (Days)"
        integer severity "Clinical Severity Level (1, 2, 3)"
        text surgical_mix "Medical / Surgery"
        text discharge_time "Time of Discharge"
        text discharge_before_12pm "Yes / No"
        real revenue "Billed Amount ($)"
    }
    doctors ||--o{ admissions : "manages"
```

---

## 💡 SQL Queries & Technical Explanations

Here are the SQL queries implemented in [queries.sql](queries.sql) along with the business rationale and techniques demonstrated:

### Query 1: Doctor Performance & Specialty Workload
* **Business Goal**: Track overall caseload volume, total revenue generated, average Case Mix Index (complexity), and average length of stay per doctor, ranking them inside their clinical specialty.
* **SQL Techniques**: `GROUP BY` aggregates, `JOIN`, and `RANK() OVER (PARTITION BY ... ORDER BY ... DESC)`.

```sql
SELECT 
    d.doctor_name,
    a.specialty,
    COUNT(a.admission_id) AS total_cases,
    ROUND(SUM(a.revenue), 2) AS total_revenue,
    ROUND(AVG(a.cmi_value), 3) AS avg_cmi,
    ROUND(AVG(a.los), 2) AS avg_los,
    RANK() OVER(PARTITION BY a.specialty ORDER BY SUM(a.revenue) DESC) AS revenue_rank_in_specialty
FROM admissions a
JOIN doctors d ON a.doctor_license = d.doctor_license
GROUP BY d.doctor_license, d.doctor_name, a.specialty
ORDER BY a.specialty, revenue_rank_in_specialty;
```

---

### Query 2: Case Severity & Billing Correlation
* **Business Goal**: Determine how clinical severity levels scale against financial billing and length of stay (LOS) across Inpatient (IP), Outpatient (OP), and Day Care (DC) services.
* **SQL Techniques**: Conditional `CASE WHEN` to map numeric levels `1, 2, 3` to labels, multi-level grouping.

```sql
SELECT 
    case_type,
    severity AS severity_level,
    CASE severity
        WHEN 1 THEN 'Mild'
        WHEN 2 THEN 'Moderate'
        WHEN 3 THEN 'Severe'
        ELSE 'Unknown'
    END AS severity_label,
    COUNT(admission_id) AS total_cases,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(AVG(revenue), 2) AS avg_revenue,
    ROUND(AVG(los), 2) AS avg_los
FROM admissions
GROUP BY case_type, severity
ORDER BY case_type, severity_level;
```

---

### Query 3: Monthly Revenue & 3-Month Rolling Average
* **Business Goal**: Evaluate seasonal revenue surges and calculate Month-over-Month (MoM) growth rates and smooth rolling trends.
* **SQL Techniques**: CTE, SQLite date formatting `strftime()`, `LAG() OVER`, and `AVG() OVER (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`.

```sql
WITH monthly_revenue AS (
    SELECT 
        strftime('%Y-%m', month_date) AS billing_month,
        COUNT(admission_id) AS monthly_cases,
        SUM(revenue) AS total_revenue
    FROM admissions
    GROUP BY strftime('%Y-%m', month_date)
)
SELECT 
    billing_month,
    monthly_cases,
    ROUND(total_revenue, 2) AS total_revenue,
    ROUND(
        ((total_revenue - LAG(total_revenue, 1) OVER (ORDER BY billing_month)) / 
        LAG(total_revenue, 1) OVER (ORDER BY billing_month)) * 100, 2
    ) AS mom_growth_pct,
    ROUND(
        AVG(total_revenue) OVER (
            ORDER BY billing_month 
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS rolling_3_month_avg_revenue
FROM monthly_revenue
ORDER BY billing_month;
```

---

### Query 4: Demographic Case Profiling by Age Group
* **Business Goal**: Contrast patient age demographic profiles and billing numbers across visit types.
* **SQL Techniques**: Dynamic age calculation (`2025 - dob`), conditional age group binning, CTE, and custom sorting logic.

```sql
WITH patient_ages AS (
    SELECT 
        case_type,
        gender,
        (2025 - dob) AS age,
        revenue
    FROM admissions
)
SELECT 
    case_type,
    CASE 
        WHEN age < 18 THEN 'Under 18'
        WHEN age BETWEEN 18 AND 35 THEN '18-35'
        WHEN age BETWEEN 36 AND 55 THEN '36-55'
        WHEN age BETWEEN 56 AND 75 THEN '56-75'
        ELSE 'Over 75'
    END AS age_group,
    COUNT(*) AS case_count,
    ROUND(AVG(revenue), 2) AS avg_revenue,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM patient_ages
GROUP BY case_type, age_group
ORDER BY case_type, 
         CASE age_group
             WHEN 'Under 18' THEN 1
             WHEN '18-35' THEN 2
             WHEN '36-55' THEN 3
             WHEN '56-75' THEN 4
             ELSE 5
         END;
```

---

### Query 5: Financial Weights of Specialties & Top Contributing Payers
* **Business Goal**: Filter specialties where the average bill exceeds the hospital-wide average, and isolate the top 3 contributing insurance plans for each.
* **SQL Techniques**: Nested CTEs, `HAVING` aggregate filters, and `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ... DESC)` partitioning.

```sql
WITH global_avg AS (
    SELECT AVG(revenue) AS overall_avg FROM admissions
),
high_cost_specialties AS (
    SELECT 
        specialty,
        AVG(revenue) AS specialty_avg_revenue
    FROM admissions
    WHERE specialty IS NOT NULL
    GROUP BY specialty
    HAVING AVG(revenue) > (SELECT overall_avg FROM global_avg)
),
payer_rankings AS (
    SELECT 
        a.specialty,
        a.insurance_payer,
        SUM(a.revenue) AS payer_total_revenue,
        ROW_NUMBER() OVER (PARTITION BY a.specialty ORDER BY SUM(a.revenue) DESC) AS rank
    FROM admissions a
    JOIN high_cost_specialties hcs ON a.specialty = hcs.specialty
    GROUP BY a.specialty, a.insurance_payer
)
SELECT 
    pr.specialty,
    ROUND(hcs.specialty_avg_revenue, 2) AS specialty_avg_revenue,
    pr.insurance_payer,
    ROUND(pr.payer_total_revenue, 2) AS payer_total_revenue,
    pr.rank AS payer_rank
FROM payer_rankings pr
JOIN high_cost_specialties hcs ON pr.specialty = hcs.specialty
WHERE pr.rank <= 3
ORDER BY hcs.specialty_avg_revenue DESC, pr.specialty, pr.rank;
```

---

## 📈 Operational Insights

1. **Service Revenue Concentration**: Inpatient stays represent the core financial driver of the hospital, averaging **$45,000 to $65,000+** per stay. Outpatient services remain high-volume (308 cases) but low-ticket (~$1,000 average).
2. **Clinical Severity Scaling**: The cost scales heavily with severity in Inpatient admissions: Mild stays cost **$47.8k**, Moderate stays cost **$61.1k**, and Severe stays cost **$66.8k**. Length of Stay (LOS) remains relatively stable at **4.0 - 4.3 days** regardless of severity, indicating cost variance is driven by equipment/medication rather than bed-days.
3. **Payer Vulnerability**: **PureWin Insurance** is the #1 payer across all five high-cost specialties (contributing **$672k** in General Surgery alone). Any renegotiation or loss of this contract presents a major financial risk.
4. **Monthly Volatility**: Hospital revenue shows significant month-to-month variance. June ($977.8k) and September ($879.8k) show sharp positive spikes, while August ($429.5k) and November ($372.7k) exhibit sharp declines.

---

## 🛠️ Installation & Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/your-username/healthcare-sql-analysis.git
   cd healthcare-sql-analysis
   ```

2. **Install Dependencies**:
   Ensure Python 3.x is installed, then run:
   ```bash
   pip install pandas matplotlib seaborn
   ```

3. **Ingest the CSV Data**:
   Build the SQLite schema and import the normalized records:
   ```bash
   python load_data.py
   ```

4. **Execute SQL Analysis**:
   Run the analysis script to execute queries and render the dashboard plots:
   ```bash
   python run_analysis.py
   ```

---

## 🖼️ Visualization Gallery

The following plots are exported to the `/plots` folder after execution:
* **`doctor_performance.png`**: Multi-axis comparison of doctor caseload volume and their revenue generation.
* **`monthly_revenue_trend.png`**: Monthly revenue curves showing seasonal spikes overlayed with the 3-month rolling average trend line.
* **`severity_insights.png`**: Double subplot illustrating average billing and Length of Stay (LOS) across severities and case types.
