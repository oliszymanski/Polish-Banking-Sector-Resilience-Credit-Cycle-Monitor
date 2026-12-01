class IngestionError(Exception):
    """Base exception for all banking monitor ingestion failures."""


class ExtractionError(IngestionError):
    """Raised when an upstream HTTP API or Excel file cannot be fetched."""


class ContractViolationError(IngestionError):
    """Raised when parsed data violates schema, grain, or financial domain rules."""
