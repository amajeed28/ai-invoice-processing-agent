import json
import sys
from pathlib import Path
from typing import Optional

import anthropic
import PyPDF2
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

HIGH_VALUE_THRESHOLD = 10_000.00  # invoices above this amount are routed for human approval


# --- Data models ---

class LineItem(BaseModel):
    description: str
    quantity: float = 1.0
    unit_price: float
    total: float


class Invoice(BaseModel):
    vendor: str
    invoice_number: str
    date: str  # ISO 8601 (YYYY-MM-DD)
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal: float
    tax: Optional[float] = None
    total: float
    currency: str = "USD"
    payment_terms: Optional[str] = None


# --- Extraction ---

EXTRACTION_SYSTEM = """You are an invoice data extraction specialist. Extract all structured
data precisely as it appears in the document. Follow these rules:
- Use ISO 8601 format for dates (YYYY-MM-DD)
- Use ISO 4217 currency codes (USD, EUR, GBP, etc.)
- Default quantity to 1.0 when not stated on a line item
- Leave tax as null if not present
- Preserve payment terms exactly as written (e.g. "Net 30", "Due on receipt")"""


def extract_pdf_text(pdf_path: str) -> str:
    with open(pdf_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(p for p in pages if p.strip())


def call_claude(pdf_text: str, client: anthropic.Anthropic) -> Invoice:
    # cache_control on the system prompt so repeated calls across a batch share one cache entry
    response = client.messages.parse(
        model="claude-opus-4-7",
        max_tokens=2048,
        system=[
            {
                "type": "text",
                "text": EXTRACTION_SYSTEM,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[
            {
                "role": "user",
                "content": f"Extract the invoice data from this document:\n\n{pdf_text}",
            }
        ],
        output_format=Invoice,
    )
    return response.parsed_output


# --- Validation (business rules) ---

def validate(invoice: Invoice, processed_dir: Path) -> list[str]:
    """Returns a list of rule violations. Empty list means the invoice is clean."""
    reasons = []

    # Required field checks
    if not invoice.vendor.strip():
        reasons.append("vendor name is missing")
    if not invoice.invoice_number.strip():
        reasons.append("invoice number is missing")
    if not invoice.date.strip():
        reasons.append("invoice date is missing")
    if invoice.total <= 0:
        reasons.append(f"invalid total amount: {invoice.total}")

    # High-value threshold — flag for human approval
    if invoice.total > HIGH_VALUE_THRESHOLD:
        reasons.append(
            f"total {invoice.currency} {invoice.total:,.2f} exceeds "
            f"approval threshold of {invoice.currency} {HIGH_VALUE_THRESHOLD:,.2f}"
        )

    # Duplicate detection — scan already-processed invoices
    for existing_file in processed_dir.glob("*.json"):
        try:
            data = json.loads(existing_file.read_text())
            if data.get("invoice_number") == invoice.invoice_number:
                reasons.append(
                    f"duplicate invoice number '{invoice.invoice_number}' "
                    f"already in {existing_file.name}"
                )
                break
        except (json.JSONDecodeError, KeyError):
            pass

    return reasons


# --- Output ---

def save_result(invoice: Invoice, source: str, flagged: bool, reasons: list[str]) -> Path:
    """Write extracted invoice data as JSON to processed/."""
    processed_dir = Path("processed")
    processed_dir.mkdir(exist_ok=True)
    out = processed_dir / f"{Path(source).stem}.json"
    payload = invoice.model_dump()
    payload["_meta"] = {"source_file": source, "flagged": flagged, "flag_reasons": reasons}
    out.write_text(json.dumps(payload, indent=2))
    return out


def queue_for_review(invoice: Invoice, source: str, reasons: list[str]) -> None:
    """Append flagged invoice summary to outputs/exceptions.json for human review."""
    Path("outputs").mkdir(exist_ok=True)
    exceptions_file = Path("outputs") / "exceptions.json"

    entries = []
    if exceptions_file.exists():
        try:
            entries = json.loads(exceptions_file.read_text())
        except json.JSONDecodeError:
            pass

    entries.append(
        {
            "source_file": source,
            "invoice_number": invoice.invoice_number,
            "vendor": invoice.vendor,
            "total": invoice.total,
            "currency": invoice.currency,
            "flag_reasons": reasons,
        }
    )
    exceptions_file.write_text(json.dumps(entries, indent=2))


# --- Pipeline ---

def process_invoice(pdf_path: str, client: anthropic.Anthropic) -> dict:
    source = Path(pdf_path).name
    processed_dir = Path("processed")
    processed_dir.mkdir(exist_ok=True)

    pdf_text = extract_pdf_text(pdf_path)
    if not pdf_text.strip():
        print(f"  [SKIP] {source} — no extractable text")
        return {}

    invoice = call_claude(pdf_text, client)
    reasons = validate(invoice, processed_dir)
    flagged = bool(reasons)

    if flagged:
        queue_for_review(invoice, source, reasons)
        print(f"  [FLAGGED] {source} → {'; '.join(reasons)}")
    else:
        print(f"  [OK]      {source} → {invoice.vendor} | {invoice.currency} {invoice.total:,.2f}")

    out = save_result(invoice, source, flagged, reasons)
    print(f"            saved → {out}")
    return invoice.model_dump()


if __name__ == "__main__":
    invoice_dir = Path("invoices")
    pdfs = sorted(invoice_dir.glob("*.pdf")) if invoice_dir.exists() else []

    if not pdfs:
        print("No PDFs found in invoices/ — add some and re-run.")
        sys.exit(0)

    client = anthropic.Anthropic()
    print(f"Processing {len(pdfs)} invoice(s)...\n")

    for pdf_file in pdfs:
        print(f"→ {pdf_file.name}")
        process_invoice(str(pdf_file), client)

    print("\nDone. Check processed/ for JSON results, outputs/exceptions.json for flagged items.")
