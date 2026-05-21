"""
app.py — Flask web UI for ContractOps AI.
Run with: python app.py
"""

import logging
from flask import Flask, request, jsonify, render_template_string
from orchestrator import run_contract_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Pre-loaded test documents
# ---------------------------------------------------------------------------
SAMPLE_DOCS = {
    "acme": """VENDOR INVOICE
Vendor: ACME Corp
Invoice #: INV-2024-0042
Date Issued: 2024-06-01
Payment Due: 2024-07-01
Services Rendered: Cloud infrastructure consulting and setup for Q2 2024.
Total Amount Due: $4,500.00
Payment Terms: Net 30. Standard terms apply.""",

    "initech": """MASTER SERVICE AGREEMENT
Vendor: Initech LLC
Contract #: MSA-2024-0099
Effective Date: 2024-06-15
Payment Due: 2024-09-15
Scope: Enterprise software licensing and 12-month support retainer.
Total Contract Value: $75,000.00
Special Clauses:
  - Auto-renewal clause: Contract renews automatically unless cancelled 90 days prior.
  - Liability cap waived for data breaches caused by vendor negligence.""",

    "cyberdyne": """INVOICE
Vendor: Cyberdyne Systems
Invoice #: CYB-2024-007
Date Issued: 2024-06-20
Payment Due: 2024-07-20
Description: Robotics hardware components — batch order #7.
Total Amount Due: $2,000.00
Payment Terms: Net 30."""
}

# ---------------------------------------------------------------------------
# HTML Template
# ---------------------------------------------------------------------------
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>ContractOps AI</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'Segoe UI', system-ui, sans-serif;
    background: #0f1117;
    color: #e2e8f0;
    min-height: 100vh;
  }

  header {
    background: #1a1d27;
    border-bottom: 1px solid #2d3148;
    padding: 18px 32px;
    display: flex;
    align-items: center;
    gap: 12px;
  }
  header .logo { font-size: 22px; font-weight: 700; color: #fff; }
  header .logo span { color: #6366f1; }
  header .badge {
    font-size: 11px;
    background: #6366f120;
    color: #818cf8;
    border: 1px solid #6366f140;
    padding: 3px 10px;
    border-radius: 20px;
    font-weight: 600;
    letter-spacing: .5px;
  }

  .layout {
    display: grid;
    grid-template-columns: 420px 1fr;
    gap: 0;
    height: calc(100vh - 61px);
  }

  /* ── LEFT PANEL ── */
  .left-panel {
    background: #1a1d27;
    border-right: 1px solid #2d3148;
    display: flex;
    flex-direction: column;
    padding: 24px;
    gap: 16px;
    overflow-y: auto;
  }

  .section-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #64748b;
    text-transform: uppercase;
    margin-bottom: 4px;
  }

  .sample-btns {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .sample-btn {
    background: #252836;
    border: 1px solid #2d3148;
    color: #cbd5e1;
    padding: 10px 14px;
    border-radius: 8px;
    cursor: pointer;
    text-align: left;
    font-size: 13px;
    transition: all .15s;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .sample-btn:hover { background: #2d3148; border-color: #6366f1; color: #fff; }
  .sample-btn .tag {
    font-size: 10px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 20px;
  }
  .tag-approved  { background: #16a34a20; color: #4ade80; border: 1px solid #16a34a40; }
  .tag-high-risk { background: #dc262620; color: #f87171; border: 1px solid #dc262640; }

  textarea {
    background: #252836;
    border: 1px solid #2d3148;
    color: #e2e8f0;
    border-radius: 8px;
    padding: 12px;
    font-size: 13px;
    font-family: 'Cascadia Code', 'Fira Code', monospace;
    resize: vertical;
    min-height: 200px;
    line-height: 1.6;
    outline: none;
    transition: border-color .15s;
  }
  textarea:focus { border-color: #6366f1; }

  .run-btn {
    background: #6366f1;
    color: #fff;
    border: none;
    padding: 12px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: background .15s;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
  }
  .run-btn:hover { background: #4f46e5; }
  .run-btn:disabled { background: #374151; color: #6b7280; cursor: not-allowed; }

  /* ── RIGHT PANEL ── */
  .right-panel {
    padding: 28px 32px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }

  .placeholder {
    margin: auto;
    text-align: center;
    color: #374151;
  }
  .placeholder .icon { font-size: 48px; margin-bottom: 12px; }
  .placeholder p { font-size: 15px; }

  /* ── RESULT CARDS ── */
  .result-header {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 20px 24px;
    border-radius: 12px;
    border: 1px solid;
  }
  .result-header.approved {
    background: #16a34a10;
    border-color: #16a34a40;
  }
  .result-header.high-risk {
    background: #dc262610;
    border-color: #dc262640;
  }
  .result-header .big-icon { font-size: 36px; }
  .result-header .decision-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-bottom: 4px;
  }
  .approved .decision-label { color: #4ade80; }
  .high-risk .decision-label { color: #f87171; }
  .result-header .vendor-name { font-size: 20px; font-weight: 700; color: #fff; }

  .cards-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }

  .card {
    background: #1a1d27;
    border: 1px solid #2d3148;
    border-radius: 12px;
    padding: 18px 20px;
  }
  .card-title {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: #64748b;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .field-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 7px 0;
    border-bottom: 1px solid #1e2130;
    font-size: 13px;
  }
  .field-row:last-child { border-bottom: none; }
  .field-label { color: #64748b; }
  .field-value { color: #e2e8f0; font-weight: 500; text-align: right; max-width: 60%; }

  .status-pill {
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 20px;
  }
  .pill-approved      { background: #16a34a20; color: #4ade80; border: 1px solid #16a34a40; }
  .pill-pending       { background: #d9770620; color: #fb923c; border: 1px solid #d9770640; }
  .pill-blacklisted   { background: #dc262620; color: #f87171; border: 1px solid #dc262640; }
  .pill-unverified    { background: #71717a20; color: #a1a1aa; border: 1px solid #71717a40; }
  .pill-low           { background: #16a34a20; color: #4ade80; border: 1px solid #16a34a40; }
  .pill-medium        { background: #d9770620; color: #fb923c; border: 1px solid #d9770640; }
  .pill-high          { background: #dc262620; color: #f87171; border: 1px solid #dc262640; }

  .clauses-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 4px;
  }
  .clause-item {
    background: #d9770610;
    border: 1px solid #d9770630;
    border-left: 3px solid #fb923c;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
    color: #cbd5e1;
    line-height: 1.5;
  }
  .no-clauses { font-size: 13px; color: #4ade80; }

  .audit-trail {
    background: #1a1d27;
    border: 1px solid #2d3148;
    border-radius: 12px;
    padding: 18px 20px;
  }
  .audit-log {
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 4px;
  }
  .log-entry {
    font-size: 12px;
    font-family: 'Cascadia Code', 'Fira Code', monospace;
    color: #94a3b8;
    padding: 5px 10px;
    background: #0f1117;
    border-radius: 5px;
    line-height: 1.5;
  }
  .log-entry.rule { color: #fbbf24; }
  .log-entry.final-approved { color: #4ade80; }
  .log-entry.final-risk { color: #f87171; }

  .delivery-box {
    border-radius: 12px;
    padding: 18px 20px;
    border: 1px solid;
  }
  .delivery-box.approved {
    background: #16a34a08;
    border-color: #16a34a40;
  }
  .delivery-box.high-risk {
    background: #dc262608;
    border-color: #dc262640;
  }
  .delivery-title {
    font-size: 13px;
    font-weight: 700;
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .approved .delivery-title { color: #4ade80; }
  .high-risk .delivery-title { color: #f87171; }
  .delivery-detail { font-size: 12px; color: #94a3b8; line-height: 1.8; }
  .delivery-detail span { color: #e2e8f0; font-weight: 500; }

  /* spinner */
  .spinner {
    width: 16px; height: 16px;
    border: 2px solid #ffffff40;
    border-top-color: #fff;
    border-radius: 50%;
    animation: spin .6s linear infinite;
    display: none;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  .error-box {
    background: #dc262610;
    border: 1px solid #dc262640;
    border-radius: 10px;
    padding: 16px 20px;
    color: #f87171;
    font-size: 13px;
  }
</style>
</head>
<body>

<header>
  <div class="logo">Contract<span>Ops</span> AI</div>
  <div class="badge">ENTERPRISE ORCHESTRATOR</div>
</header>

<div class="layout">

  <!-- LEFT: Input Panel -->
  <div class="left-panel">
    <div>
      <div class="section-label">Quick Test Cases</div>
      <div class="sample-btns">
        <button class="sample-btn" onclick="loadSample('acme')">
          ACME Corp — $4,500
          <span class="tag tag-approved">APPROVED</span>
        </button>
        <button class="sample-btn" onclick="loadSample('initech')">
          Initech LLC — $75,000
          <span class="tag tag-high-risk">HIGH RISK</span>
        </button>
        <button class="sample-btn" onclick="loadSample('cyberdyne')">
          Cyberdyne Systems — $2,000
          <span class="tag tag-high-risk">HIGH RISK</span>
        </button>
      </div>
    </div>

    <div>
      <div class="section-label">Document Text</div>
      <textarea id="docInput" placeholder="Paste a vendor invoice or contract here..."></textarea>
    </div>

    <button class="run-btn" id="runBtn" onclick="runPipeline()">
      <div class="spinner" id="spinner"></div>
      <span id="btnText">▶ Run Pipeline</span>
    </button>
  </div>

  <!-- RIGHT: Results Panel -->
  <div class="right-panel" id="results">
    <div class="placeholder">
      <div class="icon">📄</div>
      <p>Load a test case or paste a document to get started.</p>
    </div>
  </div>

</div>

<script>
const SAMPLES = {{ samples|tojson }};

function loadSample(key) {
  document.getElementById('docInput').value = SAMPLES[key];
}

async function runPipeline() {
  const text = document.getElementById('docInput').value.trim();
  if (!text) return;

  const btn     = document.getElementById('runBtn');
  const spinner = document.getElementById('spinner');
  const btnText = document.getElementById('btnText');

  btn.disabled      = true;
  spinner.style.display = 'block';
  btnText.textContent   = 'Processing...';

  try {
    const res  = await fetch('/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: text })
    });
    const data = await res.json();

    if (data.error) {
      renderError(data.error);
    } else {
      renderResult(data);
    }
  } catch (e) {
    renderError(e.message);
  } finally {
    btn.disabled          = false;
    spinner.style.display = 'none';
    btnText.textContent   = '▶ Run Pipeline';
  }
}

function pillClass(val) {
  const map = {
    'APPROVED': 'pill-approved',
    'PENDING_REVIEW': 'pill-pending',
    'BLACKLISTED': 'pill-blacklisted',
    'UNVERIFIED': 'pill-unverified',
    'LOW': 'pill-low',
    'MEDIUM': 'pill-medium',
    'HIGH': 'pill-high'
  };
  return map[val] || 'pill-unverified';
}

function renderResult(d) {
  const isApproved = d.routing_decision === 'APPROVED';
  const cls        = isApproved ? 'approved' : 'high-risk';
  const icon       = isApproved ? '✅' : '🚨';
  const label      = isApproved ? 'Contract Approved' : 'High Risk — Manual Review Required';

  const clauses = d.flagged_clauses.length
    ? d.flagged_clauses.map(c => `<div class="clause-item">⚠ ${c}</div>`).join('')
    : `<span class="no-clauses">✓ No flagged clauses detected</span>`;

  const logs = d.routing_logs.map(l => {
    let extra = '';
    if (l.includes('RULE TRIGGERED')) extra = ' rule';
    else if (l.includes('APPROVED'))  extra = ' final-approved';
    else if (l.includes('HIGH_RISK')) extra = ' final-risk';
    return `<div class="log-entry${extra}">${l}</div>`;
  }).join('');

  const deliveryContent = isApproved
    ? `<div class="delivery-detail">
        Endpoint: <span>accounting-system.internal/api/invoices/ingest</span><br>
        Vendor: <span>${d.vendor_name}</span><br>
        Amount: <span>$${Number(d.total_amount).toLocaleString('en-US', {minimumFractionDigits:2})}</span><br>
        Due Date: <span>${d.due_date}</span>
       </div>`
    : `<div class="delivery-detail">
        Channel: <span>#compliance-leadership</span><br>
        Vendor: <span>${d.vendor_name}</span><br>
        ERP Status: <span>${d.erp_status}</span><br>
        Action: <span>Do not process — awaiting manual approval</span>
       </div>`;

  const deliveryTitle = isApproved
    ? '📨 Webhook sent → Accounting System'
    : '🔔 Slack alert sent → #compliance-leadership';

  document.getElementById('results').innerHTML = `
    <div class="result-header ${cls}">
      <div class="big-icon">${icon}</div>
      <div>
        <div class="decision-label">${label}</div>
        <div class="vendor-name">${d.vendor_name}</div>
      </div>
    </div>

    <div class="cards-grid">
      <div class="card">
        <div class="card-title">📋 Extracted Document</div>
        <div class="field-row">
          <span class="field-label">Vendor</span>
          <span class="field-value">${d.vendor_name}</span>
        </div>
        <div class="field-row">
          <span class="field-label">Amount</span>
          <span class="field-value">$${Number(d.total_amount).toLocaleString('en-US', {minimumFractionDigits:2})}</span>
        </div>
        <div class="field-row">
          <span class="field-label">Due Date</span>
          <span class="field-value">${d.due_date}</span>
        </div>
      </div>

      <div class="card">
        <div class="card-title">🔍 ERP Audit Result</div>
        <div class="field-row">
          <span class="field-label">ERP Status</span>
          <span class="field-value"><span class="status-pill ${pillClass(d.erp_status)}">${d.erp_status}</span></span>
        </div>
        <div class="field-row">
          <span class="field-label">Risk Score</span>
          <span class="field-value"><span class="status-pill ${pillClass(d.risk_score || 'UNVERIFIED')}">${d.risk_score || 'N/A'}</span></span>
        </div>
        <div class="field-row">
          <span class="field-label">Decision</span>
          <span class="field-value"><span class="status-pill ${isApproved ? 'pill-approved' : 'pill-blacklisted'}">${d.routing_decision}</span></span>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-title">⚠ Flagged Clauses</div>
      <div class="clauses-list">${clauses}</div>
    </div>

    <div class="audit-trail">
      <div class="card-title">🪵 Audit Trail</div>
      <div class="audit-log">${logs}</div>
    </div>

    <div class="delivery-box ${cls}">
      <div class="delivery-title">${deliveryTitle}</div>
      ${deliveryContent}
    </div>
  `;
}

function renderError(msg) {
  document.getElementById('results').innerHTML =
    `<div class="error-box">❌ Pipeline error: ${msg}</div>`;
}
</script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template_string(HTML, samples=SAMPLE_DOCS)


@app.route("/run", methods=["POST"])
def run():
    data = request.get_json()
    doc_text = (data or {}).get("document", "").strip()
    if not doc_text:
        return jsonify({"error": "No document text provided."}), 400

    try:
        state = run_contract_pipeline(doc_text)
        return jsonify({
            "vendor_name":       state.extracted_data.vendor_name,
            "total_amount":      state.extracted_data.total_amount,
            "due_date":          state.extracted_data.due_date,
            "flagged_clauses":   state.extracted_data.flagged_clauses,
            "erp_status":        state.audit_result.erp_status,
            "risk_score":        state.audit_result.risk_score,
            "routing_decision":  state.routing_decision,
            "routing_logs":      state.routing_logs,
        })
    except Exception as e:
        app.logger.error(f"Pipeline error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
