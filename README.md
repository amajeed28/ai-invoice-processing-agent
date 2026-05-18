# AI Invoice Processing Agent

An agentic system that reads PDF invoices, extracts structured data using Claude AI, validates against business rules, and routes exceptions for human approval. Built with Python, Claude API, and n8n.

## Project Structure

```
ai-invoice-agent/
├── invoices/       # Input PDF invoices
├── processed/      # Extracted JSON data
├── outputs/        # Reports and summaries
├── extract.py      # Core extraction script
├── requirements.txt
└── .env.example
```

## Setup

1. Clone the repo
2. Copy `.env.example` to `.env` and add your Anthropic API key
3. Install dependencies: `pip install -r requirements.txt`
4. Place PDF invoices in the `invoices/` folder
5. Run: `python extract.py`
