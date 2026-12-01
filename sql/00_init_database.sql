IF DB_ID('PolandBankingAnalytics') IS NULL CREATE DATABASE PolandBankingAnalytics;

GO

USE PolandBankingAnalytics;
GO

IF SCHEMA_ID('raw') IS NULL EXEC ('CREATE SCHEMA raw');
IF SCHEMA_ID('staging') IS NULL EXEC ('CREATE SCHEMA staging');
IF SCHEMA_ID('intermediate') IS NULL EXEC ('CREATE SCHEMA intermediate');
IF SCHEMA_ID('marts') IS NULL EXEC ('CREATE SCHEMA marts');
GO

IF OBJECT_ID('raw.knf_monthly_metrics', 'U') IS NULL
CREATE TABLE raw.knf_monthly_metrics (
   reporting_month DATE NOT NULL,
   sector_segment VARCHAR(32) NOT NULL,
   sheet_name VARCHAR(64) NOT NULL,
   metric_code VARCHAR(64) NOT NULL,
   metric_value DECIMAL(18, 4) NULL,
   unit VARCHAR(32) NOT NULL,
   source_file VARCHAR(255) NOT NULL,
   loaded_at_utc DATETIME2(0) NOT NULL,
   CONSTRAINT pk_raw_knf_monthly PRIMARY KEY (reporting_month, sector_segment, metric_code)
);
GO

IF OBJECT_ID('raw.macro_series', 'U') IS NULL
CREATE TABLE raw.macro_series (
    reporting_month  DATE           NOT NULL,
    indicator_code   VARCHAR(64)    NOT NULL,
    indicator_value  DECIMAL(18, 4) NOT NULL,
    source_system    VARCHAR(32)    NOT NULL,
    loaded_at_utc    DATETIME2(0)   NOT NULL,
    CONSTRAINT pk_raw_macro_series PRIMARY KEY (reporting_month, indicator_code)
);
GO