import hashlib
import json
from pathlib import Path
from typing import Dict, Any, Optional

class HistoryManager:
    def __init__(self, project_path: Path):
        project_hash = hashlib.sha256(str(project_path.absolute()).encode()).hexdigest()
        self.forge_dir = Path.home() / ".cache" / "renpyforge" / "history" / project_hash
        self.history_file = self.forge_dir / "optimization_history.json"
        self.history = self._load()

    def _load(self) -> Dict[str, Any]:
        if self.history_file.exists():
            try:
                with open(self.history_file, "r") as f:
                    return json.load(f)
            except:
                pass
        return {}

    def get_entry(self, relative_path: str) -> Optional[Dict[str, Any]]:
        return self.history.get(relative_path)

    def add_entry(self, relative_path: str, data: Dict[str, Any]):
        self.history[relative_path] = data

    def save(self):
        self.forge_dir.mkdir(parents=True, exist_ok=True)
        with open(self.history_file, "w") as f:
            json.dump(self.history, f, indent=4)
