"""The correction loop, with the model calls replaced by fixed functions (no network)."""

import asyncio

from src.orchestrator import BriefToAssetOrchestrator
from src.policy_tools import LocalPolicyTools
from src.schemas import AssetDraft, CampaignBrief

BRIEF = CampaignBrief(
    campaign_id="CMP-2026-001",
    product_line="investments",
    audience_segment="affluent_investors",
    primary_objective="Diversify fixed-income portfolio",
    channel="in_app_banner",
)

BAD_DRAFT = AssetDraft(
    headline="Invista hoje com retorno garantido",
    body_copy="Diversifique sua carteira com risco zero no aplicativo.",
    cta_label="Começar agora",
    visual_prompt="Minimalist dark-slate banking chart illustration",
    disclaimer="Consulte condições.",
)


def good_draft(policy) -> AssetDraft:
    return AssetDraft(
        headline="Diversifique sua carteira com transparência",
        body_copy="Explore opções de renda fixa alinhadas ao seu perfil de investidor.",
        cta_label="Conhecer opções",
        visual_prompt="Minimalist dark-slate banking chart illustration",
        disclaimer=str(policy["mandatory_disclaimer"]),
    )


def test_self_correction_recovers_from_policy_violation():
    seen_feedback = []

    async def generator(brief, policy, feedback):
        seen_feedback.append(feedback)
        return BAD_DRAFT if feedback is None else good_draft(policy)

    async def judge(brief, draft, policy):
        return 0.94 if "transparência" in draft.headline else 0.62

    orchestrator = BriefToAssetOrchestrator(LocalPolicyTools(), generator, judge, max_iterations=3)
    result = asyncio.run(orchestrator.run(BRIEF))

    assert result.status == "READY_FOR_HUMAN_REVIEW"
    assert result.iterations_used == 2
    assert result.evaluation.deterministic_passed is True
    assert result.evaluation.rubric_score >= 0.90
    # The second attempt received the violations found in the first one.
    assert seen_feedback[0] is None
    assert "retorno garantido" in seen_feedback[1]
    assert "Missing exact mandatory disclaimer" in seen_feedback[1]


def test_escalates_when_the_draft_never_passes():
    async def generator(brief, policy, feedback):
        return BAD_DRAFT

    async def judge(brief, draft, policy):
        return 0.40

    orchestrator = BriefToAssetOrchestrator(LocalPolicyTools(), generator, judge, max_iterations=2)
    result = asyncio.run(orchestrator.run(BRIEF))

    assert result.status == "ESCALATED_MANUAL_INTERVENTION"
    assert result.iterations_used == 2
    assert result.evaluation.deterministic_passed is False
    assert result.evaluation.violations


def test_over_long_copy_is_a_violation():
    async def generator(brief, policy, feedback):
        draft = good_draft(policy)
        return draft.model_copy(update={"cta_label": "x" * 40})

    async def judge(brief, draft, policy):
        return 0.99

    orchestrator = BriefToAssetOrchestrator(LocalPolicyTools(), generator, judge, max_iterations=1)
    result = asyncio.run(orchestrator.run(BRIEF))

    assert result.status == "ESCALATED_MANUAL_INTERVENTION"
    assert any("cta_label" in v for v in result.evaluation.violations)
