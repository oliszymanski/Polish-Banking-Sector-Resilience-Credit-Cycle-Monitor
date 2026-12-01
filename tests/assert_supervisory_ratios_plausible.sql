SELECT
    reporting_month,
    lcr_pct,
    tcr_pct,
    npl_ratio_pct,
    loan_to_deposit_pct
FROM {{ ref('int_credit_cycle_metrics') }}
WHERE lcr_pct <= 0 OR lcr_pct > 1000
   OR tcr_pct <= 0 OR tcr_pct > 100
   OR npl_ratio_pct < 0 OR npl_ratio_pct > 50
   OR loan_to_deposit_pct <= 0 OR loan_to_deposit_pct > 250;
