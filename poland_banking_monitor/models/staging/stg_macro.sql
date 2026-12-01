{{ config(materialized='view', schema='staging') }}

WITH source_data AS (
    SELECT
        CAST(DATEFROMPARTS(YEAR(reporting_month), MONTH(reporting_month), 1) AS DATE) AS reporting_month,
        UPPER(LTRIM(RTRIM(indicator_code))) AS indicator_code,
        CAST(indicator_value AS DECIMAL(18, 4)) AS indicator_value,
        UPPER(LTRIM(RTRIM(source_system))) AS source_system,
        CAST(loaded_at_utc AS DATETIME2(0)) AS loaded_at_utc,
        ROW_NUMBER() OVER (
            PARTITION BY
                DATEFROMPARTS(YEAR(reporting_month), MONTH(reporting_month), 1),
                UPPER(LTRIM(RTRIM(indicator_code)))
            ORDER BY loaded_at_utc DESC
        ) AS row_num
    FROM {{ source('poland_banking_raw', 'macro_series') }}
    WHERE reporting_month IS NOT NULL
      AND indicator_code IS NOT NULL
      AND indicator_value IS NOT NULL
)
SELECT
    reporting_month,
    indicator_code,
    indicator_value,
    source_system,
    loaded_at_utc
FROM source_data
WHERE row_num = 1;
