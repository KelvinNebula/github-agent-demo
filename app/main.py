import argparse
import json

from .agent import Agent
from .config import GITHUB_OWNER, GITHUB_REPO, GITHUB_TOKEN, get_missing_required_env
from .github_client import GitHubClient


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the GitHub Autonomous Agent against a natural language instruction."
    )
    parser.add_argument("instruction", help="Natural language instruction for the agent.")
    args = parser.parse_args()

    missing = get_missing_required_env()
    if missing:
        print(
            json.dumps(
                {
                    "error": "Missing required environment variables: " + ", ".join(missing) + ".",
                    "hint": "Please copy .env.example to .env and fill them in.",
                }
            )
        )
        return 1

    client = GitHubClient(token=GITHUB_TOKEN, owner=GITHUB_OWNER, repo=GITHUB_REPO)
    agent = Agent(client=client)

    try:
        report = agent.execute(args.instruction)
        print(json.dumps(report, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), indent=2)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
