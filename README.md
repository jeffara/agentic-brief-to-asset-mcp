# Brief-to-asset workflow with OpenAI Structured Outputs and an MCP policy server

Takes a campaign brief (JSON) and returns marketing copy plus an image prompt, checked against brand rules and ready for a human to approve or reject.

A generator model writes the draft. Deterministic checks and a judge model review it. If the draft fails, the orchestrator sends the specific failures back to the generator and tries again, up to a fixed number of attempts. The brand rules live in a separate process and are reached through the Model Context Protocol (MCP).

Last revised 2026-12-30. Verified with Python 3.11 and 3.13, `openai` 3.77.0 and `mcp` 2.4.1.

## What the tests cover, and what they do not

| Part | How it is exercised |
|---|---|
| Correction loop (`src/orchestrator.py`) | Unit tests with fixed generator and judge functions |
| Brand-policy server (`src/mcp_brand_server.py`) | A real MCP client starts the server as a subprocess and calls both tools over stdio |
| Generator and judge (`src/openai_roles.py`) | The real OpenAI SDK builds and parses the requests; the HTTP endpoint returns canned answers |
| `python -m src.run` | End to end, with the API base URL pointed at a local server that returns canned answers |

No test calls `api.openai.com`. The tests prove that the requests ask for a strict JSON schema and that the loop reacts correctly to the answers. They say nothing about the quality of the copy a given model writes.

## Prerequisites

- Python 3.11 or newer.
- To run a brief against the API: an OpenAI API key and the name of a model that supports Structured Outputs.

## Run the tests

```bash
pip install -e ".[dev]"
pytest -q
```

The tests need no API key and make no network calls outside `127.0.0.1`.

## Run one brief against the OpenAI API

```bash
export OPENAI_API_KEY=...        # your key
export OPENAI_MODEL=...          # a model that supports Structured Outputs
python -m src.run examples/brief.json
```

The command starts the brand-policy server as a subprocess, makes one generator call and one judge call per attempt, and prints the approval package:

```json
{
  "campaign_id": "CMP-2026-001",
  "status": "READY_FOR_HUMAN_REVIEW",
  "iterations_used": 2,
  "final_draft": {
    "headline": "Diversifique sua carteira com transparência",
    "body_copy": "Explore opções de renda fixa alinhadas ao seu perfil de investidor.",
    "cta_label": "Conhecer opções",
    "visual_prompt": "Minimalist dark-slate banking chart illustration",
    "disclaimer": "Rentabilidade passada não representa garantia de resultados futuros."
  },
  "evaluation": {
    "deterministic_passed": true,
    "rubric_score": 0.95,
    "pass_threshold": 0.9,
    "violations": [],
    "revision_instructions": null
  }
}
```

This sample is the output of the end-to-end test, where the model answers are canned. A live run prints the same structure with whatever the model writes.

Each attempt sends the brief, the brand policy and any revision feedback to the OpenAI API.

Optional settings:

| Variable | Default | Meaning |
|---|---|---|
| `MAX_CORRECTION_ITERATIONS` | `3` | Attempts before the package is escalated |
| `PASS_THRESHOLD` | `0.90` | Minimum judge score, from 0 to 1 |
| `OPENAI_BASE_URL` | OpenAI's API | Read by the OpenAI SDK; the tests use it to reach the local server |

## How it works

```mermaid
flowchart LR
    A[Brief JSON] --> B[Orchestrator]
    B -->|get_brand_policy| C[Brand-policy MCP server]
    B --> D[Generator<br/>Responses API, schema AssetDraft]
    D --> E[Deterministic checks<br/>validate_lexicon over MCP, length limits]
    D --> F[Judge<br/>Responses API, schema JudgeVerdict]
    E --> G{Passed and score at threshold?}
    F --> G
    G -->|no, attempts left| D
    G -->|yes| H[READY_FOR_HUMAN_REVIEW]
    G -->|no, attempts used| I[ESCALATED_MANUAL_INTERVENTION]
```

| File | Role |
|---|---|
| `src/schemas.py` | Pydantic models. `AssetDraft` and `JudgeVerdict` are also the Structured Outputs schemas |
| `src/brand_policy.py` | Sample rules: tone, mandatory disclaimer and forbidden terms for three product lines |
| `src/mcp_brand_server.py` | MCP server that exposes `get_brand_policy` and `validate_lexicon` |
| `src/policy_tools.py` | The orchestrator's access to the rules, in-process or through an MCP client |
| `src/openai_roles.py` | Generator and judge, each one call to `responses.parse` |
| `src/orchestrator.py` | The bounded correction loop |
| `src/run.py` | Command-line entry point |

A draft is approved only when it has no deterministic violation and the judge score reaches the threshold. The feedback for the next attempt lists every violation by name, for example `Forbidden regulatory phrase detected: 'risco zero'`.

## Limitations

- The brand policies are sample data written for this repository. They are not the rules of any institution.
- The forbidden-term check is a case-insensitive substring match. It misses paraphrases and inflected forms.
- The judge score is a single number from one model call. Nothing here calibrates it against human reviewers.
- `visual_prompt` is text. The workflow does not generate or check an image.
- There is no retry, rate-limit handling or cost tracking around the API calls.
- Each run starts a new MCP server process over stdio. There is no long-running or remote deployment.

## Errors you may see

| Message | Cause |
|---|---|
| `openai.OpenAIError: Missing credentials. Please pass an api_key ...` | `OPENAI_API_KEY` is not set |
| `Set OPENAI_MODEL to a model that supports Structured Outputs (see .env.example).` | `OPENAI_MODEL` is not set |
| `1 validation error for CampaignBrief ... Input should be 'retail_banking', 'investments' or 'credit_card'` | The brief names a product line the sample policies do not cover |
| `The model returned no draft (refusal or incomplete output).` | The model refused or the answer was cut off before the JSON was complete |

## License

MIT. See `LICENSE`.
