from typing import Dict, List


BRAND_POLICIES: Dict[str, Dict[str, object]] = {
    "retail_banking": {
        "tone": "Clear, trustworthy, jargon-free financial guidance.",
        "mandatory_disclaimer": "Sujeito à análise de crédito e condições contratuais.",
        "forbidden_terms": ["garantia de lucro", "risco zero", "aprovado na hora sem análise", "100% garantido"],
    },
    "investments": {
        "tone": "Transparent, suitability-aware, institutional clarity.",
        "mandatory_disclaimer": "Rentabilidade passada não representa garantia de resultados futuros.",
        "forbidden_terms": ["retorno garantido", "risco zero", "lucre fácil", "100% seguro"],
    },
    "credit_card": {
        "tone": "Objective, benefit-focused, transparent about fees.",
        "mandatory_disclaimer": "Consulte o CET e o regulamento completo do programa no app.",
        "forbidden_terms": ["sem limite para sempre", "aprovado sem consulta", "grátis vitalício garantido"],
    },
}


class BrandPolicyMCPServer:
    """MCP-compatible local tool server exposing enterprise brand & regulatory rules."""

    def list_tools(self) -> List[Dict[str, str]]:
        return [
            {"name": "get_brand_policy", "description": "Fetch tone, disclaimer, and forbidden terms for a product line."},
            {"name": "validate_lexicon", "description": "Deterministically scan draft copy for prohibited regulatory claims."},
        ]

    def get_brand_policy(self, product_line: str) -> Dict[str, object]:
        if product_line not in BRAND_POLICIES:
            raise ValueError(f"Unsupported product_line: {product_line}")
        return BRAND_POLICIES[product_line]

    def validate_lexicon(self, product_line: str, full_text: str, disclaimer: str) -> List[str]:
        policy = self.get_brand_policy(product_line)
        violations: List[str] = []
        lowered = full_text.lower()

        for term in policy["forbidden_terms"]:
            if term.lower() in lowered:
                violations.append(f"Forbidden regulatory phrase detected: '{term}'")

        expected_disclaimer = str(policy["mandatory_disclaimer"])
        if expected_disclaimer.lower() not in disclaimer.lower():
            violations.append(f"Missing exact mandatory disclaimer: '{expected_disclaimer}'")

        return violations
