import json
from datetime import datetime
from typing import Any, Dict, List, Optional


class Reporter:
    def __init__(self) -> None:
        self.report: Dict[str, Any] = {
            "instruction": "",
            "planned_steps": [],
            "executed_steps": [],
            "success": True,
            "failed_steps": [],
            "recovered_failures": [],
            "synthesized_capabilities": [],
            "memory_updates": [],
            "api_call_count": 0,
            "execution_time_seconds": 0.0,
            "learning_signal": {},
            "final_message": "",
        }

    def add_planned_steps(self, steps: List[Dict[str, Any]]) -> None:
        self.report["planned_steps"] = steps

    def add_executed_step(self, step: Dict[str, Any]) -> None:
        self.report["executed_steps"].append(step)

    def mark_failed(self, step: Dict[str, Any], error: str) -> None:
        self.report["success"] = False
        self.report["failed_steps"].append({"step": step, "error": error})

    def add_recovered_failure(self, message: str) -> None:
        self.report["recovered_failures"].append(message)

    def add_synthesized_capability(self, capability_name: str) -> None:
        self.report["synthesized_capabilities"].append(capability_name)

    def add_memory_update(self, update: str) -> None:
        self.report["memory_updates"].append(update)

    def add_performance(self, api_call_count: int, execution_time_seconds: float) -> None:
        self.report["api_call_count"] = api_call_count
        self.report["execution_time_seconds"] = round(execution_time_seconds, 2)

    def set_learning_signal(self, data: Dict[str, Any]) -> None:
        self.report["learning_signal"] = data

    def set_instruction(self, instruction: str) -> None:
        self.report["instruction"] = instruction

    def set_final_message(self, message: str) -> None:
        self.report["final_message"] = message

    def render(self) -> str:
        return json.dumps(self.report, indent=2)

    def to_dict(self) -> Dict[str, Any]:
        return self.report.copy()
