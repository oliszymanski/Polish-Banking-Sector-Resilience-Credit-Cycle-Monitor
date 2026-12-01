{{ config(materialized='table', schema='marts') }}

WITH metrics AS (
    SELECT
        reporting_month,
        CAST(total_loans_pln_m AS DECIMAL(18, 4))             AS total_loans_pln_m,
        CAST(household_mortgages_pln_m AS DECIMAL(18, 4))     AS household_mortgages_pln_m,
        CAST(total_deposits_pln_m AS DECIMAL(18, 4))          AS total_deposits_pln_m,
        CAST(loan_to_deposit_pct AS DECIMAL(18, 4))           AS loan_to_deposit_pct,
        CAST(household_mortgage_share_pct AS DECIMAL(18, 4))  AS household_mortgage_share_pct,
        CAST(credit_growth_yoy_pct AS DECIMAL(18, 4))         AS credit_growth_yoy_pct,
        CAST(credit_growth_3m_ann_pct AS DECIMAL(18, 4))      AS credit_growth_3m_ann_pct,
        CAST(mortgage_growth_yoy_pct AS DECIMAL(18, 4))       AS mortgage_growth_yoy_pct,
        CAST(npl_ratio_pct AS DECIMAL(18, 4))                 AS npl_ratio_pct,
        CAST(npl_yoy_change_pp AS DECIMAL(18, 4))             AS npl_yoy_change_pp,
        CAST(tcr_pct AS DECIMAL(18, 4))                       AS tcr_pct,
        CAST(lcr_pct AS DECIMAL(18, 4))                       AS lcr_pct,
        CAST(nsfr_pct AS DECIMAL(18, 4))                      AS nsfr_pct,
        CAST(roe_pct AS DECIMAL(18, 4))                       AS roe_pct
    FROM {{ ref('int_credit_cycle_metrics') }}
    WHERE reporting_month IS NOT NULL
)
SELECT
    reporting_month,
    total_loans_pln_m,
    household_mortgages_pln_m,
    total_deposits_pln_m,
    loan_to_deposit_pct,
    household_mortgage_share_pct,
    credit_growth_yoy_pct,
    credit_growth_3m_ann_pct,
    mortgage_growth_yoy_pct,
    npl_ratio_pct,
    npl_yoy_change_pp,
    CAST(credit_growth_3m_ann_pct - credit_growth_yoy_pct AS DECIMAL(18, 4))
        AS credit_momentum_spread_pp,
    CASE
        WHEN credit_growth_yoy_pct IS NULL AND credit_growth_3m_ann_pct IS NULL
            THEN 'INSUFFICIENT_HISTORY'
        WHEN credit_growth_yoy_pct < 0 AND COALESCE(credit_growth_3m_ann_pct, credit_growth_yoy_pct) < 0
            THEN 'CONTRACTION'
        WHEN credit_growth_yoy_pct >= 0 AND COALESCE(credit_growth_3m_ann_pct, credit_growth_yoy_pct) >= credit_growth_yoy_pct
            THEN 'EXPANSION_ACCELERATING'
        WHEN credit_growth_yoy_pct >= 0 AND credit_growth_3m_ann_pct < credit_growth_yoy_pct
            THEN 'EXPANSION_DECELERATING'
        ELSE 'TRANSITIONAL'
    END AS credit_cycle_phase,
    tcr_pct,
    lcr_pct,
    nsfr_pct,
    roe_pct
FROM metrics;
