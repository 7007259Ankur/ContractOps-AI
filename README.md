# ContractOps AI

A mini multi-agent enterprise orchestrator that automatically reads vendor invoices, checks vendor trust status, and routes contracts to the right team — built with Python and the Groq API.

---

## What it does

1. You paste a vendor invoice or contract
2. Agent 1 extracts the vendor name, amount, due date, and any risky clauses
3. Agent 2 checks the vendor against your ERP database
4. The system automatically decides: approve it or escalate it
5. Results are shown in a clean web UI

---

## Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/your-username/contractops-ai.git
cd contractops-ai
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Groq API key

Get a free key at [console.groq.com](https://console.groq.com)

```bash
cp .env.example .env
```

Open `.env` and set:

```
GROQ_API_KEY=your_key_here
```

### 5. Run the web UI

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

### 6. Or run the terminal version

```bash
python main.py
```

---

## Project Structure

```
contractops-ai/
├── app.py            ← Flask web UI
├── main.py           ← Terminal test runner
├── orchestrator.py   ← Pipeline coordinator + business rules
├── agents.py         ← Agent 1 (IDP Parser) + Agent 2 (Auditor)
├── tools.py          ← ERP lookup tool
├── state.py          ← Shared workflow state (Pydantic)
├── mock_erp.json     ← Mock vendor database
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Routing Logic

| Condition | Decision | Action |
|---|---|---|
| Vendor BLACKLISTED | HIGH_RISK | Slack alert → #compliance |
| Amount > $10,000 | HIGH_RISK | Slack alert → #compliance |
| Vendor not in ERP | HIGH_RISK | Slack alert → #compliance |
| All clear | APPROVED | Webhook → accounting system |

---

## Test Cases

| Vendor | Amount | Expected | Why |
|---|---|---|---|
| ACME Corp | $4,500 | APPROVED | Clean vendor, low amount |
| Initech LLC | $75,000 | HIGH_RISK | Amount exceeds $10,000 |
| Cyberdyne Systems | $2,000 | HIGH_RISK | Vendor is blacklisted |
