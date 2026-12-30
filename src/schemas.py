from typing import List, Literal, Optional

from pydantic import BaseModel, Field

# Channel limits are enforced as deterministic checks (see check_limits) rather than
# as schema constraints, so an over-long draft becomes feedback for the next attempt
# instead of a validation error.
HEADLINE_MAX_CHARS = 90
BODY_MAX_CHARS = 420
CTA_MAX_CHARS = 32


class CampaignBrief(BaseModel):
    campaign_id: str
    product_line: Literal["retail_banking", "investments", "credit_card"]
    audience_segment: str
    primary_objective: str
    channel: Literal["mobile_push", "email", "in_app_banner"]
    locale: str = "pt-BR"


class AssetDraft(BaseModel):
    """What the generator must return. Also used as the Structured Outputs schema."""

    headline: str
    body_copy: str
    cta_label: str
    visual_prompt: str
    disclaimer: str


class JudgeVerdict(BaseModel):
    """What the judge must return. Also used as the Structured Outputs schema."""

    score: float
    rationale: str


class ComplianceEvaluation(BaseModel):
    deterministic_passed: bool
    rubric_score: float = Field(..., ge=0.0, le=1.0)
    pass_threshold: float = Field(0.90, ge=0.0, le=1.0)
    violations: List[str] = Field(default_factory=list)
    revision_instructions: Optional[str] = None

    @property
    def approved_for_hitl(self) -> bool:
        return self.deterministic_passed and self.rubric_score >= self.pass_threshold


class HITLApprovalPackage(BaseModel):
    campaign_id: str
    status: Literal["READY_FOR_HUMAN_REVIEW", "ESCALATED_MANUAL_INTERVENTION"]
    iterations_used: int
    final_draft: AssetDraft
    evaluation: ComplianceEvaluation


def check_limits(draft: AssetDraft) -> List[str]:
    """Deterministic length checks for the three copy fields."""
    violations: List[str] = []
    for label, value, limit in (
        ("headline", draft.headline, HEADLINE_MAX_CHARS),
        ("body_copy", draft.body_copy, BODY_MAX_CHARS),
        ("cta_label", draft.cta_label, CTA_MAX_CHARS),
    ):
        if len(value) > limit:
            violations.append(f"{label} has {len(value)} characters; the limit is {limit}")
    return violations
