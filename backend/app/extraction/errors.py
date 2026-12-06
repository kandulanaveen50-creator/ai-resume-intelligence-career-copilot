from typing import Any


class DocumentExtractionError(ValueError):
    def __init__(
        self,
        code: str,
        message: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.metadata = metadata or {}
