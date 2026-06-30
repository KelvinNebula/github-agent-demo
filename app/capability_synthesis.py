from datetime import datetime
from typing import Any, Dict, Optional

from .memory import CapabilityMemoryStore
from .github_client import GitHubApiError, GitHubClient


class CapabilityRegistry:
    def __init__(self, memory_store: CapabilityMemoryStore, client: GitHubClient):
        self.memory_store = memory_store
        self.client = client
        self.registry: Dict[str, Dict[str, Any]] = {}
        self.runtime_capability_map: Dict[str, Any] = {}
        self.registry = self._load_registry()

    def _load_registry(self) -> Dict[str, Dict[str, Any]]:
        capabilities = []
        for cap in self.memory_store.get_all():
            normalized = dict(cap)
            normalized.setdefault("endpoint_or_operations", normalized.get("endpoint") or "")
            capabilities.append(normalized)
        return {cap["name"]: cap for cap in capabilities if cap.get("name")}

    def _ensure_runtime_implementation(self, name: str, capability: Dict[str, Any]) -> None:
        if name in self.runtime_capability_map:
            capability["implementation"] = self.runtime_capability_map[name]
            return
        if name == "create_missing_label_then_apply":
            def implementation(issue_number: int, label: str) -> Any:
                self.client.create_label(name=label, color="ededed", description="Auto-created label")
                return self.client.add_label_to_issue(issue_number=issue_number, label=label)

            self.runtime_capability_map[name] = implementation
            capability["implementation"] = implementation

    def register_capability(self, name: str, description: str, endpoint: str, implementation: Any) -> None:
        now = datetime.utcnow().isoformat() + "Z"
        capability = {
            "name": name,
            "description": description,
            "endpoint_or_operations": endpoint,
            "success_count": 0,
            "failure_count": 0,
            "discovered_constraints": [],
            "created_at": now,
            "last_used_at": now,
        }
        self.runtime_capability_map[name] = implementation
        capability["implementation"] = implementation
        self.registry[name] = capability
        self.memory_store.persist_capability(capability)

    def update_usage(self, name: str, success: bool, constraint: Optional[str] = None) -> None:
        capability = self.registry.get(name)
        if not capability:
            return
        capability["success_count"] += 1 if success else 0
        capability["failure_count"] += 0 if success else 1
        if constraint:
            capability.setdefault("discovered_constraints", []).append(constraint)
        capability["last_used_at"] = datetime.utcnow().isoformat() + "Z"
        self.memory_store.persist_capability(capability)

    def synthesize_missing_label_capability(self) -> None:
        name = "create_missing_label_then_apply"
        if name in self.registry:
            self._ensure_runtime_implementation(name, self.registry[name])
            return

        def implementation(issue_number: int, label: str) -> Any:
            self.client.create_label(name=label, color="ededed", description="Auto-created label")
            return self.client.add_label_to_issue(issue_number=issue_number, label=label)

        self.register_capability(
            name=name,
            description="Create a missing label then apply it to an issue.",
            endpoint="POST /repos/{owner}/{repo}/labels + POST /repos/{owner}/{repo}/issues/{issue_number}/labels",
            implementation=implementation,
        )

    def get(self, name: str) -> Optional[Dict[str, Any]]:
        return self.registry.get(name)

    def run(self, name: str, *args: Any, **kwargs: Any) -> Any:
        capability = self.get(name)
        if not capability:
            raise ValueError(f"Capability {name} is not registered.")
        self._ensure_runtime_implementation(name, capability)
        impl = capability.get("implementation")
        if not callable(impl):
            raise ValueError(f"Capability {name} has no callable implementation.")
        try:
            result = impl(*args, **kwargs)
            self.update_usage(name, success=True)
            return result
        except GitHubApiError as error:
            self.update_usage(name, success=False, constraint=error.message)
            raise
