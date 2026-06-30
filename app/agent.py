import time
from datetime import datetime
from typing import Any, Dict, List

from .capability_synthesis import CapabilityRegistry
from .github_client import GitHubApiError, GitHubClient
from .memory import CapabilityMemoryStore, ExecutionMemoryStore
from .reporter import Reporter
from .planner import decompose_instruction


class Agent:
    def __init__(self, client: GitHubClient) -> None:
        self.client = client
        self.execution_memory = ExecutionMemoryStore()
        self.capability_memory = CapabilityMemoryStore()
        self.capability_registry = CapabilityRegistry(self.capability_memory, client)
        self.capability_registry.synthesize_missing_label_capability()
        self.reporter = Reporter()

    def _pattern_key(self, instruction: str) -> str:
        normalized = instruction.strip().lower()
        if "login timeout" in normalized:
            return "create_login_timeout_bug"
        if "needs-triage" in normalized or "open issues without labels" in normalized:
            return "apply_needs_triage"
        if "assigned to nobody" in normalized and "group them by priority" in normalized:
            return "weekly_unassigned_triage"
        return "generic"

    def execute(self, instruction: str) -> Dict[str, Any]:
        start_time = time.time()
        self.reporter.set_instruction(instruction)
        steps = decompose_instruction(instruction)
        self.reporter.add_planned_steps(steps)
        pattern_key = self._pattern_key(instruction)
        previous_run = self.execution_memory.find_similar(pattern_key)

        api_start_count = self.client.api_call_count
        reused_capability_count = 0
        step_results: List[Dict[str, Any]] = []

        for step in steps:
            try:
                result = self._run_step(step)
                self.reporter.add_executed_step({"step": step, "result": result})
                step_results.append({"step": step, "result": result})
            except Exception as exc:
                error_message = str(exc)
                self.reporter.add_executed_step({"step": step, "error": error_message})
                self.reporter.mark_failed(step, error_message)
                if isinstance(exc, GitHubApiError):
                    recovered = self._handle_github_error(step, exc)
                    if recovered:
                        reused_capability_count += 1
                    else:
                        self.reporter.set_final_message(
                            f"Execution stopped at failed step: {step.get('name')}"
                        )
                        break
                else:
                    self.reporter.set_final_message(
                        f"Execution stopped at failed step: {step.get('name')}"
                    )
                    break

        total_time = time.time() - start_time
        api_call_count = self.client.api_call_count - api_start_count
        self.reporter.add_performance(api_call_count, total_time)

        learning_signal = self._build_learning_signal(
            previous_run, api_call_count, total_time, reused_capability_count
        )
        self.reporter.set_learning_signal(learning_signal)

        final_message = self._final_message(previous_run, learning_signal)
        self.reporter.set_final_message(final_message)

        run_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "instruction": instruction,
            "pattern_key": pattern_key,
            "planned_steps": steps,
            "executed_steps": self.reporter.report["executed_steps"],
            "success": self.reporter.report["success"],
            "failed_steps": self.reporter.report["failed_steps"],
            "api_call_count": api_call_count,
            "execution_time_seconds": round(total_time, 2),
            "reused_capability_count": reused_capability_count,
            "synthesized_capabilities": self.reporter.report["synthesized_capabilities"],
            "memory_updates": self.reporter.report["memory_updates"],
            "learning_signal": learning_signal,
        }
        self.execution_memory.add_run(run_data)

        return self.reporter.to_dict()

    def _run_step(self, step: Dict[str, Any]) -> Any:
        name = step.get("name")
        if name == "create_issue":
            return self.client.create_issue(
                title=step["title"],
                body=step["body"],
                labels=step.get("labels"),
                assignees=step.get("assignees"),
            )
        if name == "list_open_issues":
            return self.client.list_open_issues()
        if name == "list_unassigned_issues":
            return self.client.list_unassigned_issues()
        if name == "apply_label_to_unlabeled_issues":
            issues = self.client.list_open_issues()
            unlabeled = [issue for issue in issues if not issue.get("labels")]
            results = []
            for issue in unlabeled:
                issue_number = issue["number"]
                try:
                    self.client.add_label_to_issue(issue_number, step["label"])
                    results.append({"issue_number": issue_number, "status": "label_applied"})
                except GitHubApiError as err:
                    self.reporter.mark_failed(step, str(err))
                    raise
            return results
        if name == "create_triage_summary_issue":
            issues = self.client.list_unassigned_issues()
            grouped = self._group_by_priority(issues, step.get("priority_labels", []))
            summary_body = self._build_summary_body(grouped)
            return self.client.create_triage_summary_issue(
                summary_title=step["summary_title"], summary_body=summary_body
            )
        raise ValueError(f"Unknown step name: {name}")

    def _group_by_priority(self, issues: List[Dict[str, Any]], priority_labels: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        grouped: Dict[str, List[Dict[str, Any]]] = {label: [] for label in priority_labels}
        grouped["other"] = []
        for issue in issues:
            labels = [label.get("name") for label in issue.get("labels", [])]
            matched = False
            for label_name in priority_labels:
                if label_name in labels:
                    grouped[label_name].append(issue)
                    matched = True
                    break
            if not matched:
                grouped["other"].append(issue)
        return grouped

    def _build_summary_body(self, grouped: Dict[str, List[Dict[str, Any]]]) -> str:
        lines = ["## Weekly Triage Summary", ""]
        for label, issues in grouped.items():
            lines.append(f"### {label}")
            if not issues:
                lines.append("- No issues found")
            else:
                for issue in issues:
                    lines.append(f"- #{issue['number']}: {issue['title']}")
            lines.append("")
        return "\n".join(lines)

    def _is_missing_label_error(self, error: GitHubApiError) -> bool:
        message = " ".join(
            part for part in [error.message, error.response.get("message", "")] if part
        ).lower()
        errors_text = " ".join(
            str(item) for item in error.response.get("errors", []) if item
        ).lower()
        if error.status_code in {404, 422} and "label" in message:
            return True
        if "label" in message and any(token in message for token in ["does not exist", "missing", "not found", "unknown"]):
            return True
        if "label" in errors_text and any(token in errors_text for token in ["missing", "not found", "does not exist", "unknown"]):
            return True
        return False

    def _handle_github_error(self, step: Dict[str, Any], error: GitHubApiError) -> bool:
        if step.get("name") == "apply_label_to_unlabeled_issues" and self._is_missing_label_error(error):
            self.capability_registry.synthesize_missing_label_capability()
            self.reporter.add_synthesized_capability("create_missing_label_then_apply")
            self.reporter.add_memory_update("Synthesized and stored create_missing_label_then_apply")
            for issue in self.client.list_open_issues():
                if not issue.get("labels"):
                    issue_number = issue["number"]
                    try:
                        self.capability_registry.run("create_missing_label_then_apply", issue_number, step["label"])
                        self.reporter.add_recovered_failure(
                            f"Label '{step['label']}' created and applied to issue #{issue_number}."
                        )
                        return True
                    except GitHubApiError:
                        continue
        if step.get("name") == "add_label_to_issue" and self._is_missing_label_error(error):
            self.capability_registry.synthesize_missing_label_capability()
            self.reporter.add_synthesized_capability("create_missing_label_then_apply")
            self.reporter.add_memory_update("Synthesized and stored create_missing_label_then_apply")
            self.capability_registry.run("create_missing_label_then_apply", step["issue_number"], step["label"])
            self.reporter.add_recovered_failure(
                f"Label '{step['label']}' created and applied to issue #{step['issue_number']}."
            )
            return True
        return False

    def _build_learning_signal(
        self,
        previous_run: Any,
        api_call_count: int,
        execution_time_seconds: float,
        reused_capability_count: int,
    ) -> Dict[str, Any]:
        signal = {
            "api_call_count": api_call_count,
            "execution_time_seconds": round(execution_time_seconds, 2),
            "failure_count": len(self.reporter.report["failed_steps"]),
            "reused_capability_count": reused_capability_count,
        }
        if previous_run:
            signal["previous_api_call_count"] = previous_run.get("api_call_count")
            signal["previous_execution_time_seconds"] = previous_run.get("execution_time_seconds")
            signal["previous_failure_count"] = len(previous_run.get("failed_steps", []))
        return signal

    def _final_message(self, previous_run: Any, learning_signal: Dict[str, Any]) -> str:
        if self.reporter.report["success"]:
            if previous_run:
                return (
                    "Completed successfully. Learning signal compared to previous run. "
                    f"API calls: {learning_signal.get('previous_api_call_count')} -> {learning_signal.get('api_call_count')}"
                )
            return "Completed successfully on first recorded run for this pattern."
        return "Completed with failures. See failed_steps for details."
