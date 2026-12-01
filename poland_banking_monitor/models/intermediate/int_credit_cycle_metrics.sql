{{ config(materialized='table', schema='intermediate') }}

WITH base AS (
    SELECT
        k.reporting_month,
        CAST(k.total_loans_pln_m AS DECIMAL(18, 4))         AS total_loans_pln_m,
        CAST(k.household_mortgages_pln_m AS DECIMAL(18, 4)) AS household_mortgages_pln_m,
        CAST(k.total_deposits_pln_m AS DECIMAL(18, 4))      AS total_deposits_pln_m,
        CAST(k.npl_ratio_pct AS DECIMAL(18, 4))             AS npl_ratio_pct,
        CAST(k.tcr_pct AS DECIMAL(18, 4))                   AS tcr_pct,
        CAST(k.lcr_pct AS DECIMAL(18, 4))                   AS lcr_pct,
        CAST(k.nsfr_pct AS DECIMAL(18, 4))                  AS nsfr_pct,
        CAST(k.roe_pct AS DECIMAL(18, 4))                   AS roe_pct
    FROM {{ ref('stg_knf_banking_sector') }} AS k
    WHERE k.sector_segment = 'TOTAL_SECTOR'
      AND k.reporting_month IS NOT NULL
),
lagged AS (
    SELECT
        reporting_month,
        total_loans_pln_m,
        household_mortgages_pln_m,
        total_deposits_pln_m,
        npl_ratio_pct,
        tcr_pct,
        lcr_pct,
        nsfr_pct,
        roe_pct,
        LAG(total_loans_pln_m, 12) OVER (ORDER BY reporting_month)         AS loans_12m_ago,
        LAG(total_loans_pln_m, 3)  OVER (ORDER BY reporting_month)         AS loans_3m_ago,
        LAG(household_mortgages_pln_m, 12) OVER (ORDER BY reporting_month) AS mortgages_12m_ago,
        LAG(npl_ratio_pct, 12) OVER (ORDER BY reporting_month)             AS npl_12m_ago
    FROM base
)
SELECT
    reporting_month,
    total_loans_pln_m,
    household_mortgages_pln_m,
    total_deposits_pln_m,
    CAST(100.0 * total_loans_pln_m / NULLIF(total_deposits_pln_m, 0) AS DECIMAL(18, 4))
        AS loan_to_deposit_pct,
    CAST(100.0 * household_mortgages_pln_m / NULLIF(total_loans_pln_m, 0) AS DECIMAL(18, 4))
        AS household_mortgage_share_pct,
    CAST(100.0 * (total_loans_pln_m - loans_12m_ago) / NULLIF(loans_12m_ago, 0) AS DECIMAL(18, 4))
        AS credit_growth_yoy_pct,
    CASE
        WHEN loans_3m_ago > 0 AND total_loans_pln_m > 0
        THEN CAST(100.0 * (POWER(CAST(total_loans_pln_m / loans_3m_ago AS FLOAT), 4.0) - 1.0) AS DECIMAL(18, 4))
        ELSE NULL
    END AS credit_growth_3m_ann_pct,
    CAST(100.0 * (household_mortgages_pln_m - mortgages_12m_ago) / NULLIF(mortgages_12m_ago, 0) AS DECIMAL(18, 4))
        AS mortgage_growth_yoy_pct,
    npl_ratio_pct,
    CAST(npl_ratio_pct - npl_12m_ago AS DECIMAL(18, 4)) AS npl_yoy_change_pp,
    tcr_pct,
    lcr_pct,
    nsfr_pct,
    roe_pct
FROM lagged;
