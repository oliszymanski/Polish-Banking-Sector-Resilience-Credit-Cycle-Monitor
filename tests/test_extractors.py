import pandas as pd
import pytest
from src.exceptions import ContractViolationError
from src.extractors.finware_extractor import FinwireMacroExtractor
from src.orchestrator import IngestionOrchestrator


class FakeWarehouseWriter:
    """In-memory test double satisfying the WarehouseWriter Protocol."""

    def __init__(self) -> None:
        self.written_tables: dict[str, pd.DataFrame] = {}

    def replace_reporting_months(
        self,
        df: pd.DataFrame,
        table_name: str,
        schema: str = "raw",
        month_col: str = "reporting_month",
    ) -> int:
        self.written_tables[f"{schema}.{table_name}"] = df.copy()
        return len(df)


def test_finwire_transform_normalizes_to_monthly_grain() -> None:
    extractor = FinwireMacroExtractor()
    raw = {
        "NBP_REF_RATE": [
            {"date": "2026-09-01", "value": "5.75"},
            {"date": "2026-09-25", "value": "5.50"},
        ]
    }
    df = extractor.transform(raw)
    assert len(df) == 1
    assert df.loc[0, "indicator_value"] == 5.50


def test_orchestrator_injects_fake_writer(monkeypatch: pytest.MonkeyPatch) -> None:
    extractor = FinwireMacroExtractor()
    monkeypatch.setattr(
        extractor,
        "extract",
        lambda: {"CPI_YOY": [{"date": "2026-10-15", "value": "4.2"}]},
    )
    writer = FakeWarehouseWriter()
    summary = IngestionOrchestrator(writer=writer, extractors=[extractor]).run_all()

    assert summary == {"finwire_macro": 1}
    assert "raw.macro_series" in writer.written_tables
