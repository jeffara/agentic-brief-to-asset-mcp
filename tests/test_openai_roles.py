"""Generator and judge against the OpenAI SDK, with the HTTP layer replaced by canned responses."""

import asyncio
import json

import httpx2
from openai import AsyncOpenAI

from src.brand_policy import get_brand_policy
from src.openai_roles import OpenAIGenerator, OpenAIJudge
from src.schemas import AssetDraft, CampaignBrief
from tests.fake_openai import response_payload, schema_name

BRIEF = CampaignBrief(
    campaign_id="CMP-2026-001",
    product_line="investments",
    audience_segment="affluent_investors",
    primary_objective="Diversify fixed-income portfolio",
    channel="in_app_banner",
)
POLICY = get_brand_policy("investments")
DRAFT = {
    "headline": "Diversifique sua carteira com transparência",
    "body_copy": "Explore opções de renda fixa alinhadas ao seu perfil de investidor.",
    "cta_label": "Conhecer opções",
    "visual_prompt": "Minimalist dark-slate banking chart illustration",
    "disclaimer": POLICY["mandatory_disclaimer"],
}


def client_returning(model_output, captured):
    def handler(request: httpx2.Request) -> httpx2.Response:
        captured.append((request.url.path, json.loads(request.content)))
        return httpx2.Response(200, json=response_payload(model_output))

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    return AsyncOpenAI(api_key="test-key", http_client=http_client, max_retries=0)


def test_generator_requests_structured_output_and_parses_the_draft():
    captured = []
    generator = OpenAIGenerator(client_returning(DRAFT, captured), model="test-model")

    draft = asyncio.run(generator(BRIEF, POLICY, "Fix: Forbidden regulatory phrase detected: 'risco zero'"))

    assert isinstance(draft, AssetDraft)
    assert draft.disclaimer == POLICY["mandatory_disclaimer"]

    path, body = captured[0]
    assert path.endswith("/responses")
    assert body["model"] == "test-model"
    assert body["text"]["format"]["type"] == "json_schema"
    assert body["text"]["format"]["strict"] is True
    assert schema_name(body) == "AssetDraft"
    # The brief, the policy fetched from the MCP server and the feedback all reach the model.
    sent = json.loads(body["input"])
    assert sent["brief"]["campaign_id"] == "CMP-2026-001"
    assert "retorno garantido" in sent["brand_policy"]["forbidden_terms"]
    assert "risco zero" in sent["revision_feedback"]


def test_judge_returns_a_score_clamped_to_the_unit_interval():
    captured = []
    judge = OpenAIJudge(client_returning({"score": 1.7, "rationale": "Clear and on brand."}, captured), model="test-model")

    score = asyncio.run(judge(BRIEF, AssetDraft(**DRAFT), POLICY))

    assert score == 1.0
    assert schema_name(captured[0][1]) == "JudgeVerdict"
