"""MCP server that exposes the brand policy rules as two tools.

Run it over stdio with:  python -m src.mcp_brand_server
"""

from typing import Any, Dict

from mcp.server.mcpserver import MCPServer

from src import brand_policy

server = MCPServer(
    "brand-policy",
    instructions="Brand tone, mandatory disclaimers and forbidden claims per product line.",
)


@server.tool()
def get_brand_policy(product_line: str) -> Dict[str, Any]:
    """Fetch tone, mandatory disclaimer and forbidden terms for a product line."""
    return brand_policy.get_brand_policy(product_line)


@server.tool()
def validate_lexicon(product_line: str, full_text: str, disclaimer: str) -> Dict[str, Any]:
    """Scan draft copy for forbidden claims and check the mandatory disclaimer."""
    return {"violations": brand_policy.validate_lexicon(product_line, full_text, disclaimer)}


def main() -> None:
    server.run()  # stdio transport


if __name__ == "__main__":
    main()
