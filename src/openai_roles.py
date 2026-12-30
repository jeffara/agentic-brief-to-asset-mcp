"""Generator and judge backed by the OpenAI Responses API with Structured Outputs."""

import json
from typing import Any, Dict, Optional

from openai import AsyncOpenAI

from src.schemas import (
    BODY_MAX_CHARS,
    CTA_MAX_CHARS,
    HEADLINE_MAX_CHARS,
    AssetDraft,
    CampaignBrief,
    JudgeVerdict,
)

GENERATOR_INSTRUCTIONS = (
    "You write marketing copy for a regulated financial institution. "
    "Write in the locale given in the brief. Follow the brand tone. "
    "Never use any of the forbidden terms. Copy the mandatory disclaimer exactly. "
    f"Limits: headline {HEADLINE_MAX_CHARS} characters, body_copy {BODY_MAX_CHARS}, "
    f"cta_label {CTA_MAX_CHARS}. visual_prompt describes one image, in English, with no text in it. "
    "If revision feedback is given, fix every point in it."
)

JUDGE_INSTRUCTIONS = (
    "You review marketing copy for a regulated financial institution. "
    "Score from 0.0 to 1.0 how well the draft follows the brand tone, serves the brief's "
    "objective and audience, and stays clear and honest. Give a one-sentence rationale. "
    "Do not reward copy that promises results or hides conditions."
)


class OpenAIGenerator:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self.client = client
        self.model = model

    async def __call__(self, brief: CampaignBrief, policy: Dict[str, Any], feedback: Optional[str]) -> AssetDraft:
        payload = {"brief": brief.model_dump(), "brand_policy": policy, "revision_feedback": feedback}
        response = await self.client.responses.parse(
            model=self.model,
            instructions=GENERATOR_INSTRUCTIONS,
            input=json.dumps(payload, ensure_ascii=False),
            text_format=AssetDraft,
        )
        if response.output_parsed is None:
            raise RuntimeError("The model returned no draft (refusal or incomplete output).")
        return response.output_parsed


class OpenAIJudge:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self.client = client
        self.model = model

    async def __call__(self, brief: CampaignBrief, draft: AssetDraft, policy: Dict[str, Any]) -> float:
        payload = {"brief": brief.model_dump(), "brand_policy": policy, "draft": draft.model_dump()}
        response = await self.client.responses.parse(
            model=self.model,
            instructions=JUDGE_INSTRUCTIONS,
            input=json.dumps(payload, ensure_ascii=False),
            text_format=JudgeVerdict,
        )
        if response.output_parsed is None:
            raise RuntimeError("The model returned no verdict (refusal or incomplete output).")
        return min(1.0, max(0.0, response.output_parsed.score))
