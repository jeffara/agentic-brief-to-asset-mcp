# Agentic Brief-to-Asset Orchestrator (OpenAI + MCP)

Clean-room reference implementation of an enterprise **multi-agent content & asset workflow** designed for regulated industries (financial services, retail, telecom). It transforms a structured campaign brief into brand-validated copy and visual prompts, enforcing **deterministic policy checks + LLM-as-a-Judge scoring** in a bounded self-correction loop before emitting a **Human-in-the-Loop (HITL)** approval payload.

## Architecture

```mermaid
flowchart LR
    A[Campaign Brief JSON] --> B[Orchestrator Agent]
    B <-->|JSON-RPC / Tool Contract| C[MCP Brand & Policy Server]
    B --> D[Draft Copy + Image Spec]
    D --> E[Compliance Evaluator<br/>Deterministic + LLM Judge]
    E -->|Score < 0.90 & iter < max| F[Self-Correction Feedback]
    F --> B
    E -->|Score >= 0.90| G[HITL Approval Payload]
```

## Key Engineering Patterns
- **Strict Contracts (`Pydantic` / Structured Outputs):** Every boundary—input brief, MCP tool payloads, draft assets, judge scores, and final approval package—is schema-validated.
- **MCP Tool Surface (`src/mcp_brand_server.py`):** Exposes brand guidelines, mandatory regulatory disclaimers, and forbidden lexicon checks behind a Model Context Protocol-compatible tool registry.
- **Bounded Self-Correction (`src/orchestrator.py`):** Feeds structured violation diagnostics back into the generator up to `MAX_CORRECTION_ITERATIONS` to prevent unbounded token burn while maximizing pass rates.

## Quickstart

```bash
pip install -e ".[dev]"
pytest -q
```
