"""The whole path used by `python -m src.run`: real MCP server over stdio, real OpenAI SDK
over HTTP, with the API endpoint replaced by a local server that returns canned answers."""

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from src.brand_policy import get_brand_policy
from src.run import run_brief
from src.schemas import CampaignBrief
from tests.fake_openai import response_payload, schema_name

POLICY = get_brand_policy("investments")
BAD_DRAFT = {
    "headline": "Invista hoje com retorno garantido",
    "body_copy": "Diversifique sua carteira com risco zero no aplicativo.",
    "cta_label": "Começar agora",
    "visual_prompt": "Minimalist dark-slate banking chart illustration",
    "disclaimer": "Consulte condições.",
}
GOOD_DRAFT = {
    "headline": "Diversifique sua carteira com transparência",
    "body_copy": "Explore opções de renda fixa alinhadas ao seu perfil de investidor.",
    "cta_label": "Conhecer opções",
    "visual_prompt": "Minimalist dark-slate banking chart illustration",
    "disclaimer": POLICY["mandatory_disclaimer"],
}


class CannedOpenAI(BaseHTTPRequestHandler):
    requests = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        CannedOpenAI.requests.append(body)
        sent = json.loads(body["input"])
        if schema_name(body) == "AssetDraft":
            answer = BAD_DRAFT if sent["revision_feedback"] is None else GOOD_DRAFT
        else:
            answer = {"score": 0.95 if sent["draft"] == GOOD_DRAFT else 0.55, "rationale": "canned"}
        data = json.dumps(response_payload(answer)).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def test_run_brief_end_to_end(monkeypatch):
    CannedOpenAI.requests = []
    http_server = HTTPServer(("127.0.0.1", 0), CannedOpenAI)
    threading.Thread(target=http_server.serve_forever, daemon=True).start()
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{http_server.server_port}/v1")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    brief = CampaignBrief(
        campaign_id="CMP-2026-001",
        product_line="investments",
        audience_segment="affluent_investors",
        primary_objective="Diversify fixed-income portfolio",
        channel="in_app_banner",
    )
    try:
        package = asyncio.run(run_brief(brief))
    finally:
        http_server.shutdown()

    assert package.status == "READY_FOR_HUMAN_REVIEW"
    assert package.iterations_used == 2
    assert package.final_draft.headline == GOOD_DRAFT["headline"]
    # Two generator calls and two judge calls reached the endpoint.
    assert [schema_name(r) for r in CannedOpenAI.requests] == ["AssetDraft", "JudgeVerdict", "AssetDraft", "JudgeVerdict"]
    # The violations found through the MCP server were sent back to the generator.
    second_generation = json.loads(CannedOpenAI.requests[2]["input"])
    assert "retorno garantido" in second_generation["revision_feedback"]
