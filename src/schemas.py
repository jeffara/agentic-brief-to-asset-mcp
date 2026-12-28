from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class CampaignBrief(BaseModel):
    campaign_id: str
    product_line: Literal["retail_banking", "investments", "credit_card"]
    audience_segment: str
    primary_objective: str
    channel: Literal["mobile_push", "email", "in_app_banner"]
    locale: str = "pt-BR"


class AssetDraft(BaseModel):
    headline: str = Field(..., max_length=90)
    body_copy: str = Field(..., max_length=420)
    cta_label: str = Field(..., max_length=32)
    visual_prompt: str
    disclaimer: str


class ComplianceEvaluation(BaseModel):
    deterministic_passed: bool
    rubric_score: float = Field(..., ge=0.0, le=1.0)
    violations: List[str] = Field(default_factory=list)
    revision_instructions: Optional[str] = None

    @property
    def approved_for_hitl(self) -> bool:
        return self.deterministic_passed and self.rubric_score >= 0.90


class HITLApprovalPackage(BaseModel):
    campaign_id: str
    status: Literal["READY_FOR_HUMAN_REVIEW", "ESCALATED_MANUAL_INTERVENTION"]
    iterations_used: int
    final_draft: AssetDraft
    evaluation: ComplianceEvaluation
