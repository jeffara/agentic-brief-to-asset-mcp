"""Two ways for the orchestrator to reach the brand policy rules.

LocalPolicyTools calls the functions in-process. McpPolicyTools calls the same
functions through an MCP client session, so the rules can live in another process.
"""

import json
from typing import Any, Dict, List, Protocol

from mcp import Client

from src import brand_policy


class PolicyTools(Protocol):
    async def get_brand_policy(self, product_line: str) -> Dict[str, Any]: ...

    async def validate_lexicon(self, product_line: str, full_text: str, disclaimer: str) -> List[str]: ...


class LocalPolicyTools:
    async def get_brand_policy(self, product_line: str) -> Dict[str, Any]:
        return brand_policy.get_brand_policy(product_line)

    async def validate_lexicon(self, product_line: str, full_text: str, disclaimer: str) -> List[str]:
        return brand_policy.validate_lexicon(product_line, full_text, disclaimer)


class McpPolicyTools:
    def __init__(self, client: Client) -> None:
        self.client = client

    async def _call(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        result = await self.client.call_tool(name, arguments)
        if result.is_error:
            detail = " ".join(getattr(block, "text", "") for block in result.content)
            raise RuntimeError(f"MCP tool '{name}' failed: {detail}")
        if result.structured_content is not None:
            return dict(result.structured_content)
        return json.loads(result.content[0].text)

    async def get_brand_policy(self, product_line: str) -> Dict[str, Any]:
        return await self._call("get_brand_policy", {"product_line": product_line})

    async def validate_lexicon(self, product_line: str, full_text: str, disclaimer: str) -> List[str]:
        payload = await self._call(
            "validate_lexicon",
            {"product_line": product_line, "full_text": full_text, "disclaimer": disclaimer},
        )
        return list(payload["violations"])
