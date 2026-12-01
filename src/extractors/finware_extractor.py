#===============================================================================
#   CLASSES
#===============================================================================

from typing import Any
import pandas as pd
import requests
from src.exceptions import ExtractionError
from src.extractors.base import BaseExtractor



#===============================================================================
#   CLASSES
#===============================================================================

class FinwireMacroExtractor(BaseExtractor):
    """Extracts monthly Polish macro indicators from public-api.finwire.pl."""

    target_table = "macro_series"
    required_columns = (
        "reporting_month",
        "indicator_code",
        "indicator_value",
        "source_system",
        "loaded_at_utc",
    )

    key_columns = ("reporting_month", "indicator_code")

    SERIES_ENDPOINTS: dict[str, str] = {
        "NBP_REF_RATE": "/v1/series/interest-rate/stopa-referencyjna",
        "CPI_YOY": "/v1/series/cpi",
        "EURPLN": "/v1/series/fx/EUR",
        "USDPLN": "/v1/series/fx/USD",
    }

    def __init__(self, base_url: str = "https://public-api.finwire.pl") -> None:
        super().__init__(source_name="finwire_macro")
        self._base_url = base_url.rstrip("/")

    def extract(self) -> dict[str, list[dict[str, Any]]]:
        payloads: dict[str, list[dict[str, Any]]] = {}
        for code, endpoint in self.SERIES_ENDPOINTS.items():
            url = f"{self._base_url}{endpoint}"
            try:
                resp = self._session.get(url, timeout=self.timeout)
                resp.raise_for_status()
                body = resp.json()
                payloads[code] = body.get("data", body) if isinstance(body, dict) else body
            except requests.RequestException as exc:
                raise ExtractionError(f"Failed fetching {code} from {url}") from exc
        return payloads

    def transform(self, raw_payload: dict[str, list[dict[str, Any]]]) -> pd.DataFrame:
        frames: list[pd.DataFrame] = []
        for code, records in raw_payload.items():
            if not records:
                continue
            df = pd.DataFrame.from_records(records)
            date_col = "date" if "date" in df.columns else df.columns[0]
            val_col = "value" if "value" in df.columns else df.columns[1]

            # Vectorized conversion to month-start grain (last observation per month)
            parsed = pd.DataFrame({
                "obs_date": pd.to_datetime(df[date_col], errors="coerce"),
                "indicator_value": pd.to_numeric(df[val_col], errors="coerce"),
            }).dropna()

            parsed["reporting_month"] = parsed["obs_date"].dt.to_period("M").dt.to_timestamp()
            monthly = (
                parsed.sort_values("obs_date")
                .groupby("reporting_month", as_index=False)
                .last()[["reporting_month", "indicator_value"]]
            )
            monthly["reporting_month"] = monthly["reporting_month"].dt.date
            monthly["indicator_code"] = code
            monthly["source_system"] = "FINWIRE"
            frames.append(monthly)

        if not frames:
            return pd.DataFrame(columns=list(self.required_columns))
        return pd.concat(frames, ignore_index=True)
