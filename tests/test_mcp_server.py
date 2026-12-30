"""The brand-policy server, reached through a real MCP client over stdio."""

import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

from src.policy_tools import McpPolicyTools

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER = StdioServerParameters(command=sys.executable, args=["-m", "src.mcp_brand_server"], cwd=str(REPO_ROOT))


def test_tools_over_stdio():
    async def scenario():
        async with Client(SERVER) as client:
            listed = await client.list_tools()
            tools = McpPolicyTools(client)
            policy = await tools.get_brand_policy("investments")
            bad = await tools.validate_lexicon("investments", "Retorno garantido e risco zero", "Consulte condições.")
            good = await tools.validate_lexicon("investments", "Renda fixa para o seu perfil", policy["mandatory_disclaimer"])
            return [tool.name for tool in listed.tools], policy, bad, good

    names, policy, bad, good = asyncio.run(scenario())

    assert sorted(names) == ["get_brand_policy", "validate_lexicon"]
    assert "retorno garantido" in policy["forbidden_terms"]
    assert len(bad) == 3  # two forbidden terms and the missing disclaimer
    assert good == []


def test_unknown_product_line_is_reported_as_an_error():
    async def scenario():
        async with Client(SERVER) as client:
            return await client.call_tool("get_brand_policy", {"product_line": "mortgages"})

    result = asyncio.run(scenario())
    assert result.is_error is True
