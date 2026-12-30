"""Canned Responses API payloads for tests. No request leaves the machine."""

import json
from typing import Any, Dict


def response_payload(model_output: Dict[str, Any]) -> Dict[str, Any]:
    """A minimal /v1/responses body whose assistant message is the given JSON object."""
    return {
        "id": "resp_test",
        "object": "response",
        "created_at": 0,
        "status": "completed",
        "model": "test-model",
        "output": [
            {
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [
                    {
                        "type": "output_text",
                        "text": json.dumps(model_output, ensure_ascii=False),
                        "annotations": [],
                    }
                ],
            }
        ],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
    }


def schema_name(request_body: Dict[str, Any]) -> str:
    """Name of the Structured Outputs schema a request asked for (AssetDraft or JudgeVerdict)."""
    return request_body["text"]["format"]["name"]
