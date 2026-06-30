import time
from typing import Any, Dict, List, Optional

import requests


class GitHubApiError(Exception):
    def __init__(self, status_code: int, message: str, response: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.response = response or {}


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token: str, owner: str, repo: str):
        self.token = token
        self.owner = owner
        self.repo = repo
        self.api_call_count = 0
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"token {self.token}",
                "Accept": "application/vnd.github.v3+json",
            }
        )

    def _request(self, method: str, path: str, **kwargs) -> Any:
        self.api_call_count += 1
        url = f"{self.BASE_URL}{path}"
        response = self.session.request(method, url, **kwargs)
        if response.status_code >= 400:
            payload = {}
            try:
                payload = response.json()
            except ValueError:
                pass
            message = payload.get("message") or response.text or "GitHub API error"
            raise GitHubApiError(response.status_code, message, payload)
        if response.status_code == 204:
            return None
        try:
            return response.json()
        except ValueError:
            return response.text

    def create_issue(
        self,
        title: str,
        body: str,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        payload = {"title": title, "body": body}
        if labels is not None:
            payload["labels"] = labels
        if assignees is not None:
            payload["assignees"] = assignees
        return self._request("POST", f"/repos/{self.owner}/{self.repo}/issues", json=payload)

    def list_open_issues(self) -> List[Dict[str, Any]]:
        return self._request("GET", f"/repos/{self.owner}/{self.repo}/issues?state=open")

    def list_unassigned_issues(self) -> List[Dict[str, Any]]:
        issues = self.list_open_issues()
        return [issue for issue in issues if not issue.get("assignees")]

    def add_label_to_issue(self, issue_number: int, label: str) -> List[Dict[str, Any]]:
        payload = {"labels": [label]}
        return self._request(
            "POST",
            f"/repos/{self.owner}/{self.repo}/issues/{issue_number}/labels",
            json=payload,
        )

    def create_label(self, name: str, color: str = "ededed", description: str = "") -> Dict[str, Any]:
        payload = {"name": name, "color": color, "description": description}
        return self._request(
            "POST", f"/repos/{self.owner}/{self.repo}/labels", json=payload
        )

    def create_triage_summary_issue(self, summary_title: str, summary_body: str) -> Dict[str, Any]:
        return self.create_issue(
            title=summary_title,
            body=summary_body,
            labels=["triage-summary"],
        )
