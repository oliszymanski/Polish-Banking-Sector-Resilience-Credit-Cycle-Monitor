{{ config(materialized='view', schema='staging') }}

WITH normalized_raw AS (
    SELECT
        CAST(DATEFROMPARTS(YEAR(reporting_month), MONTH(reporting_month), 1) AS DATE) AS reporting_month,
        UPPER(LTRIM(RTRIM(sector_segment))) AS sector_segment,
        UPPER(LTRIM(RTRIM(metric_code))) AS metric_code,
        CAST(metric_value AS DECIMAL(18, 4)) AS metric_value,
        CAST(loaded_at_utc AS DATETIME2(0)) AS loaded_at_utc
    FROM {{ source('poland_banking_raw', 'knf_monthly_metrics') }}
    WHERE reporting_month IS NOT NULL
      AND sector_segment IS NOT NULL
      AND metric_code IS NOT NULL
),
deduped AS (
    SELECT
        reporting_month,
        sector_segment,
        metric_code,
        metric_value,
        ROW_NUMBER() OVER (
            PARTITION BY reporting_month, sector_segment, metric_code
            ORDER BY loaded_at_utc DESC
        ) AS row_num
    FROM normalized_raw
)
SELECT
    reporting_month,
    sector_segment,
    CAST(MAX(CASE WHEN metric_code = 'TOTAL_LOANS_PLN_M' THEN metric_value END) AS DECIMAL(18, 4))
        AS total_loans_pln_m,
    CAST(MAX(CASE WHEN metric_code = 'HOUSEHOLD_MORTGAGES_PLN_M' THEN metric_value END) AS DECIMAL(18, 4))
        AS household_mortgages_pln_m,
    CAST(MAX(CASE WHEN metric_code = 'TOTAL_DEPOSITS_PLN_M' THEN metric_value END) AS DECIMAL(18, 4))
        AS total_deposits_pln_m,
    CAST(MAX(CASE WHEN metric_code = 'NPL_RATIO_PCT' THEN metric_value END) AS DECIMAL(18, 4))
        AS npl_ratio_pct,
    CAST(MAX(CASE WHEN metric_code = 'TCR_PCT' THEN metric_value END) AS DECIMAL(18, 4))
        AS tcr_pct,
    CAST(MAX(CASE WHEN metric_code = 'LCR_PCT' THEN metric_value END) AS DECIMAL(18, 4))
        AS lcr_pct,
    CAST(MAX(CASE WHEN metric_code = 'NSFR_PCT' THEN metric_value END) AS DECIMAL(18, 4))
        AS nsfr_pct,
    CAST(MAX(CASE WHEN metric_code = 'ROE_PCT' THEN metric_value END) AS DECIMAL(18, 4))
        AS roe_pct
FROM deduped
WHERE row_num = 1
GROUP BY
    reporting_month,
    sector_segment;
