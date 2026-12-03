from dataclasses import dataclass
from pathlib import Path

from .enums import SaveMode


@dataclass(frozen=True, slots=True)
class OperationItem:
    number: int
    source: Path
    target: Path
    mode: SaveMode
    size: int | None


@dataclass(frozen=True, slots=True)
class PlanIssue:
    code: str
    message: str
    path: Path | None = None


@dataclass(frozen=True, slots=True)
class OperationPlan:
    items: tuple[OperationItem, ...]
    empty_numbers: tuple[int, ...]
    issues: tuple[PlanIssue, ...]
    conflicts: tuple[Path, ...]

    @property
    def is_ready(self) -> bool:
        return bool(self.items) and not self.issues
