# ContractOps AI — Mini Multi-Agent Enterprise Orchestrator

A clean, file-based multi-agent pipeline built with Python and the Groq API.
No heavy frameworks — just raw orchestration mechanics you can read and learn from.

## Architecture

```
main.py
  └── orchestrator.py          ← pipeline coordinator + business rules
        ├── agents.py
        │     ├── Agent 1: IDP Parser   (Groq tool-calling → structured extraction)
        │     └── Agent 2: Auditor      (Groq tool-calling → ERP lookup)
        ├── tools.py            ← lookup_vendor_in_erp (reads mock_erp.json)
        └── state.py            ← EnterpriseWorkflowState (Pydantic)
```

## Routing Logic

| Condition                          | Decision   | Trigger                        |
|------------------------------------|------------|--------------------------------|
| Vendor BLACKLISTED in ERP          | HIGH_RISK  | Slack alert → #compliance      |
| Amount > $10,000                   | HIGH_RISK  | Slack alert → #compliance      |
| Vendor UNVERIFIED (not in ERP)     | HIGH_RISK  | Slack alert → #compliance      |
| All clear                          | APPROVED   | Webhook → accounting system    |

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add your Groq API key (free at console.groq.com)
cp .env.example .env
# Edit .env and set GROQ_API_KEY=your_key_here

# 3. Run
python main.py
```

## Test Cases

| Test | Vendor            | Amount   | Expected   | Rule Triggered        |
|------|-------------------|----------|------------|-----------------------|
| 1    | ACME Corp         | $4,500   | APPROVED   | Clean path            |
| 2    | Initech LLC       | $75,000  | HIGH_RISK  | Amount > $10,000      |
| 3    | Cyberdyne Systems | $2,000   | HIGH_RISK  | Vendor BLACKLISTED    |

## Key Concepts Demonstrated

- Deterministic playbooks: AI handles extraction, code handles routing decisions
- Context isolation: Agent 2 only receives `vendor_name`, never the full document
- Tool use: Agent 2 calls a local Python function via Groq's tool-calling API
- Structured output: Agent 1 enforces a Pydantic schema via tool-calling
- Human-in-the-loop triggers: High-risk contracts are isolated for manual review
