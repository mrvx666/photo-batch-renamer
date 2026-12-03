import re
from pathlib import Path


_PARTS = re.compile(r"(\d+)")


def natural_path_key(path: Path) -> tuple[object, ...]:
    return tuple(int(part) if part.isdigit() else part.casefold() for part in _PARTS.split(path.name))
