#===============================================================================
#   IMPORTS
#===============================================================================

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import logging
from typing import Any

from numpy._core.numeric import require
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from sqlalchemy.exc import MissingGreenlet
from urllib3.util.retry import Retry

from src.exceptions import ContractViolationError

logger = logging.getLogger(__name__)



#===============================================================================
#   CLASSES
#===============================================================================

class BaseExtractor(ABC):
    '''Abstract base extractor enforcing Extract -> Transform -> Validate'''

    target_table : str
    required_columns: tuple[str, ...]
    key_columns: tuple[str, ...]

    def __init__(self, source_name : str, timeout : int = 30) -> None:
        self.source_name = source_name
        self.timeout = timeout
        self._session = self._create_resilient_session()

    @staticmethod
    def _create_resilient_session() -> requests.Session:
        session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=0.75,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=('GET',),
        )

        adapter = HTTPAdapter(max_retries=retries)
        session.mount('https://', adapter)
        session.mount('http://', adapter)


    @abstractmethod
    def extract(self) -> Any:
        '''retrieve raw payload from API or file source'''

    @abstractmethod
    def transform(self, raw_payload : Any) -> pd.DataFrame:
        '''Transform raw payload into a normalized DataFrame matching raw schema'''

    def validate(self, df : pd.DataFrame) -> pd.DataFrame:
        missing = [ c for c in self.required_columns if c not in df.columns ]
        if missing:
            raise ContractViolationError(f'[{self.source_name}] Missing columns: {missing}')

        if df[list(self.key_columns)].isna().any().any():
                    raise ContractViolationError(f"[{self.source_name}] Null primary key detected.")

        dup_count = int(df.duplicated(subset=list(self.key_columns)).sum())
        if dup_count > 0:
            raise ContractViolationError(
                f"[{self.source_name}] Grain violation: {dup_count} duplicate keys."
            )

        return df


    def run(self) -> pd.DataFrame:
        logger.info("Running extractor: %s", self.source_name)
        raw = self.extract()
        df = self.transform(raw)
        df["loaded_at_utc"] = datetime.now(timezone.utc).replace(tzinfo=None)
        validated = self.validate(df)
        logger.info("Extractor %s produced %d valid rows", self.source_name, len(validated))
        return validated
