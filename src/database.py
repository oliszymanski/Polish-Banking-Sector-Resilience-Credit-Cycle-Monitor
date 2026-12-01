from types import TracebackType
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, URL
from src.config import DatabaseConfig


class SQLServerGateway:
    """Context-managed SQL Server adapter using driverless mssql+pymssql."""

    def __init__(self, config: DatabaseConfig) -> None:
        self._config = config
        self._engine: Engine = self._build_engine()

    def _build_engine(self) -> Engine:
        url = URL.create(
            drivername="mssql+pymssql",
            username=self._config.username,
            password=self._config.password,
            host=self._config.host,
            port=self._config.port,
            database=self._config.database,
        )
        return create_engine(url, pool_pre_ping=True)

    def __enter__(self) -> "SQLServerGateway":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._engine.dispose()

    def replace_reporting_months(
        self,
        df: pd.DataFrame,
        table_name: str,
        schema: str = "raw",
        month_col: str = "reporting_month",
    ) -> int:
        """Atomically deletes and reloads only the reporting months present in `df`."""
        if df.empty:
            return 0

        months = sorted(pd.to_datetime(df[month_col]).dt.strftime("%Y-%m-%d").unique())
        full_table = f"[{schema}].[{table_name}]"

        with self._engine.begin() as conn:
            placeholders = ", ".join(f":m_{i}" for i in range(len(months)))
            params = {f"m_{i}": m for i, m in enumerate(months)}
            conn.execute(
                text(f"DELETE FROM {full_table} WHERE {month_col} IN ({placeholders});"),
                params,
            )
            df.to_sql(
                name=table_name,
                con=conn,
                schema=schema,
                if_exists="append",
                index=False,
                chunksize=500,
            )
        return len(df)
