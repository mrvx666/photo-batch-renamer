from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class PhotoTaskItem:
    number: int
    source_path: Path | None = None
    custom_name: str | None = None
    suggested_name: str | None = None

    @property
    def original_name(self) -> str | None:
        return self.source_path.name if self.source_path else None

    @property
    def extension(self) -> str | None:
        return self.source_path.suffix if self.source_path else None
