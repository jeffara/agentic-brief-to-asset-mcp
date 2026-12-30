"""Run one brief end to end:  python -m src.run examples/brief.json

Starts the MCP brand-policy server as a subprocess, calls the OpenAI API for the
generator and the judge, and prints the approval package as JSON.
Needs OPENAI_API_KEY and OPENAI_MODEL in the environment.
"""

import asyncio
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters
from openai import AsyncOpenAI

from src.openai_roles import OpenAIGenerator, OpenAIJudge
from src.orchestrator import BriefToAssetOrchestrator
from src.policy_tools import McpPolicyTools
from src.schemas import CampaignBrief, HITLApprovalPackage

REPO_ROOT = Path(__file__).resolve().parent.parent


async def run_brief(brief: CampaignBrief) -> HITLApprovalPackage:
    model = os.environ.get("OPENAI_MODEL")
    if not model:
        sys.exit("Set OPENAI_MODEL to a model that supports Structured Outputs (see .env.example).")
    max_iterations = int(os.environ.get("MAX_CORRECTION_ITERATIONS", "3"))
    pass_threshold = float(os.environ.get("PASS_THRESHOLD", "0.90"))

    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_brand_server"],
        cwd=str(REPO_ROOT),
    )
    openai_client = AsyncOpenAI()  # reads OPENAI_API_KEY (and OPENAI_BASE_URL, if set)
    async with Client(server) as mcp_client:
        orchestrator = BriefToAssetOrchestrator(
            policy_tools=McpPolicyTools(mcp_client),
            generator_fn=OpenAIGenerator(openai_client, model),
            judge_fn=OpenAIJudge(openai_client, model),
            max_iterations=max_iterations,
            pass_threshold=pass_threshold,
        )
        return await orchestrator.run(brief)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python -m src.run <brief.json>")
    brief = CampaignBrief.model_validate_json(Path(sys.argv[1]).read_text(encoding="utf-8"))
    package = asyncio.run(run_brief(brief))
    print(package.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
