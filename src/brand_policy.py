"""Sample brand and regulatory rules.

These policies are illustrative. They are not the rules of any real institution.
"""

from typing import Any, Dict, List

BRAND_POLICIES: Dict[str, Dict[str, Any]] = {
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


def get_brand_policy(product_line: str) -> Dict[str, Any]:
    if product_line not in BRAND_POLICIES:
        raise ValueError(f"Unsupported product_line: {product_line}")
    return BRAND_POLICIES[product_line]


def validate_lexicon(product_line: str, full_text: str, disclaimer: str) -> List[str]:
    """Return one message per rule the copy breaks. An empty list means it passed."""
    policy = get_brand_policy(product_line)
    violations: List[str] = []
    lowered = full_text.lower()

    for term in policy["forbidden_terms"]:
        if term.lower() in lowered:
            violations.append(f"Forbidden regulatory phrase detected: '{term}'")

    expected = str(policy["mandatory_disclaimer"])
    if expected.lower() not in disclaimer.lower():
        violations.append(f"Missing exact mandatory disclaimer: '{expected}'")

    return violations
