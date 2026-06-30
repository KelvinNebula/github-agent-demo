import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import EXECUTION_MEMORY_PATH, CAPABILITY_MEMORY_PATH, MEMORY_BASE


def _ensure_memory_file(path: Path, default_data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps(default_data, indent=2))


class ExecutionMemoryStore:
    def __init__(self) -> None:
        self.path = EXECUTION_MEMORY_PATH
        _ensure_memory_file(self.path, {"runs": []})
        self.data = self._load()

    def _load(self) -> Dict[str, Any]:
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (FileNotFoundError, json.JSONDecodeError, ValueError):
            self.path.write_text(json.dumps({"runs": []}, indent=2), encoding="utf-8")
            return {"runs": []}

    def _save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, indent=2)

    def add_run(self, run_data: Dict[str, Any]) -> None:
        self.data.setdefault("runs", []).append(run_data)
        self._save()

    def find_similar(self, pattern_key: str) -> Optional[Dict[str, Any]]:
        runs = self.data.get("runs", [])
        for run in reversed(runs):
            if run.get("pattern_key") == pattern_key:
                return run
        return None


class CapabilityMemoryStore:
    def __init__(self) -> None:
        self.path = CAPABILITY_MEMORY_PATH
        _ensure_memory_file(self.path, {"capabilities": []})
        self.data = self._load()

    def _load(self) -> Dict[str, Any]:
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (FileNotFoundError, json.JSONDecodeError, ValueError):
            self.path.write_text(json.dumps({"capabilities": []}, indent=2), encoding="utf-8")
            return {"capabilities": []}

    def _save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, indent=2)

    def get_all(self) -> List[Dict[str, Any]]:
        return self.data.setdefault("capabilities", [])

    def _serialize_capability(self, capability: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "name": capability.get("name", ""),
            "description": capability.get("description", ""),
            "endpoint_or_operations": capability.get("endpoint_or_operations") or capability.get("endpoint") or "",
            "success_count": capability.get("success_count", 0),
            "failure_count": capability.get("failure_count", 0),
            "discovered_constraints": capability.get("discovered_constraints", []),
            "created_at": capability.get("created_at"),
            "last_used_at": capability.get("last_used_at"),
        }

    def persist_capability(self, capability: Dict[str, Any]) -> None:
        capabilities = self.get_all()
        serialized = self._serialize_capability(capability)
        existing = next((item for item in capabilities if item.get("name") == serialized.get("name")), None)
        if existing:
            existing.update(serialized)
        else:
            capabilities.append(serialized)
        self._save()
