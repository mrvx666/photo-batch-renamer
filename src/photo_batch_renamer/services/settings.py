import json
import os
from pathlib import Path


class SettingsStore:
    def __init__(self, path: Path | None = None) -> None:
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData")) / "PhotoBatchRenamer"
        self.path = path or base / "config.json"

    def load(self) -> dict[str, object]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return {}

    def save(self, values: dict[str, object]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(values, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)
