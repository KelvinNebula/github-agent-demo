# Architecture Overview

## Memory System

The memory system stores two JSON-backed artifacts:

- `execution_memory.json`: a history of instruction runs including the instruction text, planned and executed steps, API call counts, execution time, failures, reused capability count, and learning signals.
- `capability_memory.json`: a registry of synthesized capabilities with metadata such as name, description, endpoint, success/failure counts, discovered constraints, creation time, and last use.

This structure separates run history from reusable platform capabilities, making it easy to compare performance over time while preserving discovered behaviors.

## Capability Synthesis

The agent keeps a capability registry loaded from `capability_memory.json`. When a GitHub API error reveals a missing label, the agent synthesizes a new capability called `create_missing_label_then_apply`.

That capability:
1. creates the missing label,
2. applies it to the issue,
3. saves metadata in the capability registry.

On later runs, the agent can directly invoke the saved capability instead of re-deriving the recovery flow.

## Learning Signal

The learning signal compares the current run to a previous similar pattern using:
- `api_call_count`
- `execution_time_seconds`
- `failure_count`
- `reused_capability_count`

On run 1, the agent may discover and synthesize a capability after failure. On later runs for the same instruction pattern, it can reuse the saved capability and reduce failures and API calls. This is reflected in the stored run history and the generated report.
