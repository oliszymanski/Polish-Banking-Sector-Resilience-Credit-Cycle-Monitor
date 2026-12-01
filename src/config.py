from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    database: str
    username: str
    password: str

    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        password = (os.getenv("MSSQL_SA_PASSWORD") or "").strip()
        if not password:
            raise ValueError("MSSQL_SA_PASSWORD is not set in environment or .env")
        return cls(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "1433")),
            database=os.getenv("DB_NAME", "PolandBankingAnalytics"),
            username=os.getenv("DB_USER", "sa"),
            password=password,
        )