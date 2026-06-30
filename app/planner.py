import os
from typing import Any, Dict, List, Optional


def _try_gemini_plan(instruction: str) -> Optional[List[Dict[str, Any]]]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    try:
        import google.generativeai as genai
    except Exception:
        return None

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(model_name)
        prompt = (
            "Return JSON only describing a concise plan as an array of step objects for this GitHub task. "
            "Use keys name, title, body, labels, assignees, label, summary_title, priority_labels. "
            f"Instruction: {instruction}"
        )
        response = model.generate_content(prompt)
        text = getattr(response, "text", "") or ""
        if not text:
            return None
        import json

        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end != -1 and end > start:
            payload = json.loads(text[start : end + 1])
            if isinstance(payload, list):
                return payload
    except Exception:
        return None
    return None


def decompose_instruction(instruction: str) -> List[Dict[str, Any]]:
    text = instruction.strip().lower()

    gemini_steps = _try_gemini_plan(instruction)
    if gemini_steps:
        return gemini_steps

    steps: List[Dict[str, Any]] = []

    if "bug report" in text and "login timeout" in text:
        steps.append(
            {
                "name": "create_issue",
                "title": "Login timeout bug report",
                "body": (
                    "A bug report for the login timeout problem. "
                    "Investigate authentication, connection, and timeout settings."
                ),
                "labels": ["bug", "high-priority"],
                "assignees": [],
            }
        )
        return steps

    if "open issues without labels" in text or "needs-triage" in text:
        steps.append({"name": "list_open_issues"})
        steps.append(
            {
                "name": "apply_label_to_unlabeled_issues",
                "label": "needs-triage",
            }
        )
        return steps

    if "assigned to nobody" in text and "group them by priority" in text:
        steps.append({"name": "list_unassigned_issues"})
        steps.append(
            {
                "name": "create_triage_summary_issue",
                "summary_title": "Weekly unassigned issue triage summary",
                "priority_labels": ["high-priority", "medium-priority", "low-priority"],
            }
        )
        return steps

    steps.append(
        {
            "name": "create_issue",
            "title": instruction.strip(),
            "body": "Autonomous agent created this issue from the provided instruction.",
            "labels": ["automated"],
            "assignees": [],
        }
    )
    return steps
