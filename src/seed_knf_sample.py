from datetime import datetime, timezone
import pandas as pd
from src.config import DatabaseConfig
from src.database import SQLServerGateway


def build_sample_knf_df(months: int = 15) -> pd.DataFrame:
    """Generates monthly KNF TOTAL_SECTOR observations so YoY & 3M metrics populate."""
    dates = pd.date_range("2025-07-01", periods=months, freq="MS")
    loaded_at = datetime.now(timezone.utc).replace(tzinfo=None)
    rows: list[dict[str, object]] = []

    for idx, dt in enumerate(dates):
        rep_month = dt.date()
        loans = round(1_450_000.0 + idx * 4_800.0, 4)
        mortgages = round(485_000.0 + idx * 1_900.0, 4)
        deposits = round(1_920_000.0 + idx * 8_500.0, 4)
        npl = round(max(3.60, 4.35 - idx * 0.04), 4)
        tcr = round(19.40 + idx * 0.05, 4)
        lcr = round(215.0 + idx * 1.2, 4)
        nsfr = round(148.0 + idx * 0.4, 4)
        roe = round(12.80 + idx * 0.12, 4)

        metrics = {
            "TOTAL_LOANS_PLN_M": (loans, "PLN_M", "BalanceSheet"),
            "HOUSEHOLD_MORTGAGES_PLN_M": (mortgages, "PLN_M", "LoansMortgages"),
            "TOTAL_DEPOSITS_PLN_M": (deposits, "PLN_M", "BalanceSheet"),
            "NPL_RATIO_PCT": (npl, "PCT", "AssetQuality"),
            "TCR_PCT": (tcr, "PCT", "Capital"),
            "LCR_PCT": (lcr, "PCT", "Liquidity"),
            "NSFR_PCT": (nsfr, "PCT", "Liquidity"),
            "ROE_PCT": (roe, "PCT", "Profitability"),
        }

        for code, (val, unit, sheet) in metrics.items():
            rows.append({
                "reporting_month": rep_month,
                "sector_segment": "TOTAL_SECTOR",
                "sheet_name": sheet,
                "metric_code": code,
                "metric_value": val,
                "unit": unit,
                "source_file": "knf_monthly_sample_seed.xlsx",
                "loaded_at_utc": loaded_at,
            })

    return pd.DataFrame(rows)


def main() -> None:
    cfg = DatabaseConfig.from_env()
    df = build_sample_knf_df(months=15)
    with SQLServerGateway(cfg) as db:
        written = db.replace_reporting_months(
            df=df,
            table_name="knf_monthly_metrics",
            schema="raw",
        )
    print(f"Seeded/replaced {written} rows in raw.knf_monthly_metrics")


if __name__ == "__main__":
    main()
