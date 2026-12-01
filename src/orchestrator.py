#===============================================================================
#   IMPORTS
#===============================================================================
#
from collections.abc import Sequence
import logging
from src.extractors.base import BaseExtractor
from src.ports import WarehouseWriter

logger = logging.getLogger(__name__)



#===============================================================================
#   CLASSES
#===============================================================================

class IngestionOrchestrator:
    """Coordinates multiple BaseExtractor instances against any WarehouseWriter."""

    def __init__(
        self,
        writer: WarehouseWriter,
        extractors: Sequence[BaseExtractor],
    ) -> None:
        self._writer = writer
        self._extractors = extractors

    def run_all(self) -> dict[str, int]:
        summary: dict[str, int] = {}
        for extractor in self._extractors:
            df = extractor.run()
            written = self._writer.replace_reporting_months(
                df=df,
                table_name=extractor.target_table,
                schema="raw",
            )
            summary[extractor.source_name] = written
            logger.info("Loaded %d rows into raw.%s", written, extractor.target_table)
        return summary
