# GitHub Autonomous Agent

A simple Python CLI agent that converts natural language instructions into real GitHub API actions. The agent decomposes instructions into executable steps, uses persistent JSON memory, synthesizes new capabilities at runtime, and prints a structured execution report.

## Setup

1. Clone or copy this project.
2. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

3. Create a `.env` file from `.env.example` and fill in:

```text
GITHUB_TOKEN=your_github_token
GITHUB_OWNER=your_github_username_or_org
GITHUB_REPO=your_repository_name
OPENAI_API_KEY=optional
```

> Warning: this agent makes real GitHub API calls.

## Run

Use the CLI to send an instruction:

```bash
python -m app.main "Create a bug report issue for login timeout problem with high priority"
```

## Demo commands

1. Create a bug report issue:

```bash
python -m app.main "Create a bug report issue for login timeout problem with high priority."
```

2. Apply needs-triage labels:

```bash
python -m app.main "Find all open issues without labels and add the label needs-triage."
```

3. Create a weekly triage summary:

```bash
python -m app.main "Find all open issues assigned to nobody, group them by priority, and create a weekly triage summary issue."
```

## Memory files

- `memory_store/execution_memory.json`: stores past run data and learning signal comparisons.
- `memory_store/capability_memory.json`: stores discovered capabilities, usage counts, constraints, and timestamps.

## Notes

- The project uses real GitHub REST API calls.
- If a label is missing while applying it to an issue, the agent synthesizes a new capability to create the label and retry.
- Memory persists across runs so the agent can reuse discovered capabilities later.
