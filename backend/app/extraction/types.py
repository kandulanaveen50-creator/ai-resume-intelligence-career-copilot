from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DocumentText:
    text: str
    page_count: int | None
    metadata: dict[str, Any]
