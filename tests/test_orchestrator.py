from src.schemas import AssetDraft, CampaignBrief
from src.mcp_brand_server import BrandPolicyMCPServer
from src.orchestrator import BriefToAssetOrchestrator


def test_self_correction_recovers_from_policy_violation():
    mcp = BrandPolicyMCPServer()
    brief = CampaignBrief(
        campaign_id="CMP-2026-001",
        product_line="investments",
        audience_segment="affluent_investors",
        primary_objective="Diversify fixed-income portfolio",
        channel="in_app_banner",
    )

    def mock_generator(b, policy, feedback):
        if feedback is None:
            # First draft triggers forbidden regulatory claim & missing disclaimer
            return AssetDraft(
                headline="Invista hoje com retorno garantido",
                body_copy="Diversifique sua carteira com risco zero no aplicativo.",
                cta_label="Começar agora",
                visual_prompt="Minimalist dark-slate banking chart illustration",
                disclaimer="Consulte condições.",
            )
        # Corrected draft honors feedback and MCP policy
        return AssetDraft(
            headline="Diversifique sua carteira com transparência",
            body_copy="Explore opções de renda fixa alinhadas ao seu perfil de investidor.",
            cta_label="Conhecer opções",
            visual_prompt="Minimalist dark-slate banking chart illustration",
            disclaimer=str(policy["mandatory_disclaimer"]),
        )

    def mock_judge(b, draft, policy):
        return 0.94 if "transparência" in draft.headline else 0.62

    orchestrator = BriefToAssetOrchestrator(mcp, mock_generator, mock_judge, max_iterations=3)
    result = orchestrator.run(brief)

    assert result.status == "READY_FOR_HUMAN_REVIEW"
    assert result.iterations_used == 2
    assert result.evaluation.deterministic_passed is True
    assert result.evaluation.rubric_score >= 0.90
