from typing import Any, Awaitable, Callable, Dict, Optional

from src.policy_tools import PolicyTools
from src.schemas import AssetDraft, CampaignBrief, ComplianceEvaluation, HITLApprovalPackage, check_limits

GeneratorFn = Callable[[CampaignBrief, Dict[str, Any], Optional[str]], Awaitable[AssetDraft]]
JudgeFn = Callable[[CampaignBrief, AssetDraft, Dict[str, Any]], Awaitable[float]]


class BriefToAssetOrchestrator:
    """Generate a draft, check it, score it, and retry with feedback a bounded number of times."""

    def __init__(
        self,
        policy_tools: PolicyTools,
        generator_fn: GeneratorFn,
        judge_fn: JudgeFn,
        max_iterations: int = 3,
        pass_threshold: float = 0.90,
    ) -> None:
        self.policy_tools = policy_tools
        self.generator_fn = generator_fn
        self.judge_fn = judge_fn
        self.max_iterations = max_iterations
        self.pass_threshold = pass_threshold

    async def run(self, brief: CampaignBrief) -> HITLApprovalPackage:
        policy = await self.policy_tools.get_brand_policy(brief.product_line)
        feedback: Optional[str] = None
        last_draft: Optional[AssetDraft] = None
        last_eval: Optional[ComplianceEvaluation] = None

        for attempt in range(1, self.max_iterations + 1):
            draft = await self.generator_fn(brief, policy, feedback)
            combined_text = f"{draft.headline} {draft.body_copy} {draft.cta_label}"
            violations = await self.policy_tools.validate_lexicon(
                product_line=brief.product_line,
                full_text=combined_text,
                disclaimer=draft.disclaimer,
            )
            violations = violations + check_limits(draft)
            rubric_score = await self.judge_fn(brief, draft, policy)
            det_passed = len(violations) == 0

            revision_notes = None
            if not det_passed or rubric_score < self.pass_threshold:
                joined = "; ".join(violations) if violations else "Improve brand tone alignment and clarity."
                revision_notes = f"Attempt {attempt} failed (score={rubric_score:.2f}). Fix: {joined}"

            evaluation = ComplianceEvaluation(
                deterministic_passed=det_passed,
                rubric_score=rubric_score,
                pass_threshold=self.pass_threshold,
                violations=violations,
                revision_instructions=revision_notes,
            )

            last_draft, last_eval = draft, evaluation
            if evaluation.approved_for_hitl:
                return HITLApprovalPackage(
                    campaign_id=brief.campaign_id,
                    status="READY_FOR_HUMAN_REVIEW",
                    iterations_used=attempt,
                    final_draft=draft,
                    evaluation=evaluation,
                )
            feedback = revision_notes

        assert last_draft is not None and last_eval is not None
        return HITLApprovalPackage(
            campaign_id=brief.campaign_id,
            status="ESCALATED_MANUAL_INTERVENTION",
            iterations_used=self.max_iterations,
            final_draft=last_draft,
            evaluation=last_eval,
        )
