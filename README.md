# AI Invoice Processing Agent

An agentic pipeline that automates accounts-payable intake: it reads PDF invoices, extracts fully-structured data using Claude AI, validates against configurable business rules, and routes exceptions to a human-review queue — all without manual data entry.

---

## The Business Problem

Accounts-payable teams spend significant time on manual invoice processing — keying data from PDFs into ERP systems, checking for duplicates, escalating high-value approvals, and chasing missing fields. This work is:

- **Slow** — a human processor handles ~5–10 invoices per hour
- **Error-prone** — transcription mistakes cause payment delays and audit findings
- **Expensive** — AP processing costs organizations an estimated $12–15 per invoice manually vs. $2–4 automated

This agent compresses that cycle to seconds per invoice with a consistent, auditable output format.

---

## How It Works

The pipeline has four stages:

```
┌─────────────────────────────────────────────────────────────────────┐
│                      AI INVOICE PROCESSING PIPELINE                  │
└─────────────────────────────────────────────────────────────────────┘

  invoices/
  *.pdf files
      │
      ▼
┌─────────────┐
│  PDF Parser  │  PyPDF2 extracts raw text from each page
│  (PyPDF2)    │  Skips files with no extractable text
└──────┬──────┘
       │  raw text
       ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         Claude AI (Opus 4.7)                         │
│                                                                       │
│  System prompt (prompt-cached across batch for cost efficiency):      │
│  "You are an invoice data extraction specialist…"                     │
│                                                                       │
│  Structured output → Pydantic schema (Invoice + LineItem)             │
│    • vendor, invoice_number, date (ISO 8601)                          │
│    • line_items: description, qty, unit_price, total                  │
│    • subtotal, tax, total, currency (ISO 4217), payment_terms         │
└──────┬──────────────────────────────────────────────────────────────┘
       │  typed Invoice object
       ▼
┌──────────────────┐
│ Business Rules   │  Applied in order:
│ Validator        │  1. Required fields present (vendor, invoice #, date)
│                  │  2. Total amount > 0
│                  │  3. Total ≤ $10,000 (configurable threshold)
│                  │  4. Invoice number not already in processed/
└──────┬───────────┘
       │
       ├─── violations found ──────────────────────────────────┐
       │                                                        ▼
       │                                             ┌──────────────────┐
       │                                             │  Exception Queue  │
       │                                             │  outputs/         │
       │                                             │  exceptions.json  │
       │                                             │  (human review)   │
       │                                             └──────────────────┘
       │
       └─── clean ───────────────────────────────────────────┐
                                                              ▼
                                                   ┌──────────────────┐
                                                   │  Processed Store  │
                                                   │  processed/       │
                                                   │  <name>.json      │
                                                   │  (ready for ERP)  │
                                                   └──────────────────┘
```

**Prompt caching** is applied to the system prompt so that when a batch of invoices is processed in one run, the Claude API reuses the same cached context entry — reducing latency and token cost on repeated calls.

---

## Sample Output

**Clean invoice** (`processed/sample_invoice.json`):
```json
{
  "vendor": "Tech Solutions LLC",
  "invoice_number": "INV-2024-0042",
  "date": "2024-11-15",
  "line_items": [
    { "description": "Enterprise Software License (Annual)", "quantity": 1.0, "unit_price": 5000.0, "total": 5000.0 },
    { "description": "Implementation & Setup Services",      "quantity": 8.0, "unit_price": 150.0,  "total": 1200.0 },
    { "description": "Technical Support - 12 months",        "quantity": 1.0, "unit_price": 800.0,  "total": 800.0  },
    { "description": "Training & Onboarding (2 days)",        "quantity": 2.0, "unit_price": 500.0,  "total": 1000.0 }
  ],
  "subtotal": 8000.0,
  "tax": 700.0,
  "total": 8700.0,
  "currency": "USD",
  "payment_terms": "Net 30",
  "_meta": { "source_file": "sample_invoice.pdf", "flagged": false, "flag_reasons": [] }
}
```

**Flagged invoice** (`outputs/exceptions.json`):
```json
[
  {
    "source_file": "highvalue_invoice.pdf",
    "invoice_number": "INV-2024-0099",
    "vendor": "CloudInfra Partners LLC",
    "total": 48712.50,
    "currency": "USD",
    "flag_reasons": [
      "total USD 48,712.50 exceeds approval threshold of USD 10,000.00"
    ]
  }
]
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| AI / LLM | [Claude Opus 4.7](https://www.anthropic.com/claude) | Structured invoice extraction with `messages.parse()` |
| Schema validation | [Pydantic v2](https://docs.pydantic.dev/) | Type-safe `Invoice` / `LineItem` models; enforces ISO formats |
| PDF parsing | [PyPDF2](https://pypdf2.readthedocs.io/) | Extracts raw text from PDF pages |
| Prompt caching | Anthropic API `cache_control` | Reduces cost on multi-invoice batch runs |
| Environment config | [python-dotenv](https://github.com/theskumar/python-dotenv) | Loads `ANTHROPIC_API_KEY` from `.env` |
| Language | Python 3.11+ | — |

---

## Project Structure

```
ai-invoice-agent/
├── extract.py               # Core pipeline (extraction → validation → routing)
├── create_sample_invoice.py # Generates test PDFs using only stdlib (no dependencies)
├── requirements.txt
├── .env.example
├── invoices/                # Drop PDF invoices here (input)
│   ├── sample_invoice.pdf       # $8,700 — passes clean
│   └── highvalue_invoice.pdf    # $48,712.50 — flagged for approval
├── processed/               # Extracted JSON results (git-ignored, created at runtime)
└── outputs/                 # exceptions.json human-review queue (git-ignored)
```

---

## Setup

**Prerequisites:** Python 3.11+, an [Anthropic API key](https://console.anthropic.com/)

```bash
# 1. Clone
git clone https://github.com/amajeed28/ai-invoice-processing-agent.git
cd ai-invoice-processing-agent

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API key
cp .env.example .env
# Edit .env and set: ANTHROPIC_API_KEY=sk-ant-...

# 5. Run against the included sample invoices
python extract.py
```

**Expected output:**
```
Processing 2 invoice(s)...

→ highvalue_invoice.pdf
  [FLAGGED] highvalue_invoice.pdf → total USD 48,712.50 exceeds approval threshold of USD 10,000.00
            saved → processed/highvalue_invoice.json
→ sample_invoice.pdf
  [OK]      sample_invoice.pdf → Tech Solutions LLC | USD 8,700.00
            saved → processed/sample_invoice.json

Done. Check processed/ for JSON results, outputs/exceptions.json for flagged items.
```

To generate fresh test PDFs:
```bash
python create_sample_invoice.py
```

---

## Configuration

The high-value threshold is a single constant in `extract.py`:

```python
HIGH_VALUE_THRESHOLD = 10_000.00  # invoices above this are routed for human approval
```

Adjust this value and re-run. All other business rules (required fields, duplicate detection) are applied automatically.

---

## Extending the Pipeline

The JSON output in `processed/` is designed as an integration point. From here you can:

- **Push to an ERP** — POST each JSON payload to NetSuite, QuickBooks, or SAP via their REST APIs
- **Trigger approval workflows** — send `outputs/exceptions.json` entries to a Slack channel or n8n workflow
- **Build a dashboard** — load `processed/*.json` into pandas for spend analytics by vendor or period
- **Add more rules** — extend the `validate()` function with contract-number matching, PO lookups, or GL coding logic

---

## License

MIT
