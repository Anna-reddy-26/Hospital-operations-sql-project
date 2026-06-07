-- ====================================================================
-- HEALTHCARE OPERATIONS ANALYSIS - SQL QUERIES
-- ====================================================================

-- --------------------------------------------------------------------
-- QUERY 1: Doctor Performance and Workload Analysis
-- Goal: Calculate cases handled, total revenue, average CMI, and average LOS.
-- Ranks doctors within their specialty based on revenue generated using RANK() OVER.
-- --------------------------------------------------------------------
-- @name doctor_workload_and_performance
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


-- --------------------------------------------------------------------
-- QUERY 2: Case Severity and Billing Insights
-- Goal: Analyze billing and length of stay by case type and severity.
-- Uses CASE WHEN to map numerical severity levels (1, 2, 3) to category labels.
-- --------------------------------------------------------------------
-- @name case_severity_billing_insights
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


-- --------------------------------------------------------------------
-- QUERY 3: Monthly Revenue Growth & Rolling Average
-- Goal: Calculate monthly revenue, MoM percentage growth, and 3-month rolling average.
-- Uses LAG() window function for MoM growth and AVG() OVER for rolling metrics.
-- --------------------------------------------------------------------
-- @name monthly_revenue_and_rolling_avg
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


-- --------------------------------------------------------------------
-- QUERY 4: Demographic Case Profiling by Case Type and Age Group
-- Goal: Break down demographics and revenue by case type and age groups.
-- Uses CASE WHEN for custom binning and CTEs to structure patient ages.
-- --------------------------------------------------------------------
-- @name demographic_case_profile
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


-- --------------------------------------------------------------------
-- QUERY 5: Financial Weight of Specialties & Top Contributing Payers (CTE)
-- Goal: Identify high-cost specialties (above global avg revenue) and rank their top 3 payers.
-- Uses multiple CTEs, HAVING clause, and ROW_NUMBER() window partitioning.
-- --------------------------------------------------------------------
-- @name high_cost_specialties_and_payers
WITH global_avg AS (
    -- Calculate overall average billing per case
    SELECT AVG(revenue) AS overall_avg FROM admissions
),
high_cost_specialties AS (
    -- Identify specialties where average billing exceeds global average
    SELECT 
        specialty,
        AVG(revenue) AS specialty_avg_revenue
    FROM admissions
    WHERE specialty IS NOT NULL
    GROUP BY specialty
    HAVING AVG(revenue) > (SELECT overall_avg FROM global_avg)
),
payer_rankings AS (
    -- For these specialties, calculate total revenue per payer and rank them
    SELECT 
        a.specialty,
        a.insurance_payer,
        SUM(a.revenue) AS payer_total_revenue,
        ROW_NUMBER() OVER (PARTITION BY a.specialty ORDER BY SUM(a.revenue) DESC) AS rank
    FROM admissions a
    JOIN high_cost_specialties hcs ON a.specialty = hcs.specialty
    GROUP BY a.specialty, a.insurance_payer
)
-- Display high-cost specialties and their top 3 payers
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
