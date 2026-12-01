from typing import Protocol
import pandas as pd


class WarehouseWriter(Protocol):
    """Interface for idempotent warehouse loading—enables mock/in-memory testing."""

    def replace_reporting_months(
        self,
        df: pd.DataFrame,
        table_name: str,
        schema: str = "raw",
        month_col: str = "reporting_month",
    ) -> int: ...
