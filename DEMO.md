# Demo Instructions

Demo 1:

"Create a bug report issue for login timeout problem with high priority."

Expected:
- Creates a GitHub issue titled `Login timeout bug report`.
- Adds labels `bug` and `high-priority`.

Demo 2:

"Find all open issues without labels and add the label needs-triage."

Expected:
- Lists open issues.
- Identifies issues with no labels.
- Applies `needs-triage` to each unlabeled issue.
- If `needs-triage` does not exist, the agent synthesizes `create_missing_label_then_apply` and uses it.

Demo 3:

"Find all open issues assigned to nobody, group them by priority, and create a weekly triage summary issue."

Expected:
- Finds unassigned open issues.
- Groups them by priority labels such as `high-priority`, `medium-priority`, `low-priority`.
- Creates a summary issue with a weekly triage report.
