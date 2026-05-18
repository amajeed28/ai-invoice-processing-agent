"""
Generates invoices/sample_invoice.pdf — a realistic test invoice.
Uses only stdlib (no extra dependencies).
"""
import io
from pathlib import Path


def make_pdf(items: list) -> bytes:
    """
    Build a minimal but valid PDF from a list of (x, y, font_size, text) tuples.
    Coordinate origin: bottom-left of US Letter page (612 × 792 pt).
    Uses absolute text-matrix positioning (Tm operator) for reliability.
    """
    buf = io.BytesIO()
    offs: list[int] = []

    def w(data: str | bytes) -> None:
        buf.write(data.encode("latin-1") if isinstance(data, str) else data)

    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    stream_lines = [
        f"BT /F1 {sz} Tf 1 0 0 1 {x} {y} Tm ({esc(txt)}) Tj ET"
        for x, y, sz, txt in items
    ]
    content = "\n".join(stream_lines) + "\n"
    cb = content.encode("latin-1")

    w(b"%PDF-1.4\n")

    offs.append(buf.tell())
    w("1 0 obj\n<</Type /Catalog /Pages 2 0 R>>\nendobj\n")

    offs.append(buf.tell())
    w("2 0 obj\n<</Type /Pages /Kids [3 0 R] /Count 1>>\nendobj\n")

    offs.append(buf.tell())
    w(
        "3 0 obj\n"
        "<</Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]"
        " /Contents 4 0 R /Resources <</Font <</F1 5 0 R>>>>>>\n"
        "endobj\n"
    )

    offs.append(buf.tell())
    w(f"4 0 obj\n<</Length {len(cb)}>>\nstream\n")
    buf.write(cb)
    w("\nendstream\nendobj\n")

    offs.append(buf.tell())
    w(
        "5 0 obj\n"
        "<</Type /Font /Subtype /Type1 /BaseFont /Helvetica"
        " /Encoding /WinAnsiEncoding>>\n"
        "endobj\n"
    )

    xref_pos = buf.tell()
    w("xref\n0 6\n")
    w("0000000000 65535 f \n")   # each entry is exactly 20 bytes
    for o in offs:
        w(f"{o:010d} 00000 n \n")

    w(f"trailer\n<</Size 6 /Root 1 0 R>>\nstartxref\n{xref_pos}\n%%EOF\n")
    return buf.getvalue()


INVOICE = [
    # (x, y, font_size, text)

    # ── Title ──────────────────────────────────────────────────────────────
    (72, 720, 22, "INVOICE"),

    # ── Invoice meta ───────────────────────────────────────────────────────
    (72, 685, 11, "Invoice Number: INV-2024-0042"),
    (72, 670, 11, "Invoice Date:   2024-11-15"),
    (72, 655, 11, "Due Date:       2024-12-15"),
    (72, 640, 11, "Payment Terms:  Net 30"),

    # ── Bill To ────────────────────────────────────────────────────────────
    (72,  608, 12, "Bill To:"),
    (72,  593, 11, "Acme Corporation"),
    (72,  579, 11, "Attn: Accounts Payable"),
    (72,  565, 11, "123 Business Avenue, Suite 400"),
    (72,  551, 11, "New York, NY  10001"),
    (72,  537, 11, "accounts@acmecorp.com"),

    # ── From ───────────────────────────────────────────────────────────────
    (350, 608, 12, "From:"),
    (350, 593, 11, "Tech Solutions LLC"),
    (350, 579, 11, "456 Innovation Drive"),
    (350, 565, 11, "San Francisco, CA  94102"),
    (350, 551, 11, "billing@techsolutions.com"),
    (350, 537, 11, "EIN: 12-3456789"),

    # ── Line-item table header ──────────────────────────────────────────────
    (72,  505, 11, "Description"),
    (340, 505, 11, "Qty"),
    (390, 505, 11, "Unit Price"),
    (480, 505, 11, "Amount"),

    # ── Line items ─────────────────────────────────────────────────────────
    (72,  489, 11, "Enterprise Software License (Annual)"),
    (340, 489, 11, "1"),
    (390, 489, 11, "$5,000.00"),
    (480, 489, 11, "$5,000.00"),

    (72,  474, 11, "Implementation & Setup Services"),
    (340, 474, 11, "8"),
    (390, 474, 11, "$150.00"),
    (480, 474, 11, "$1,200.00"),

    (72,  459, 11, "Technical Support - 12 months"),
    (340, 459, 11, "1"),
    (390, 459, 11, "$800.00"),
    (480, 459, 11, "$800.00"),

    (72,  444, 11, "Training & Onboarding (2 days on-site)"),
    (340, 444, 11, "2"),
    (390, 444, 11, "$500.00"),
    (480, 444, 11, "$1,000.00"),

    # ── Totals ─────────────────────────────────────────────────────────────
    (390, 413, 11, "Subtotal:"),
    (480, 413, 11, "$8,000.00"),

    (390, 399, 11, "Tax (8.75%):"),
    (480, 399, 11, "$700.00"),

    (390, 381, 13, "TOTAL DUE:"),
    (480, 381, 13, "$8,700.00"),

    # ── Currency & banking ─────────────────────────────────────────────────
    (72, 350, 11, "Currency: USD"),
    (72, 336, 11, "Bank: First National Bank"),
    (72, 322, 11, "Account: 1234567890   Routing: 021000021"),

    # ── Footer note ────────────────────────────────────────────────────────
    (72, 295, 10, "Please include invoice number on all payments. Thank you for your business!"),
]


HIGHVALUE_INVOICE = [
    # ── Title ──────────────────────────────────────────────────────────────
    (72, 720, 22, "INVOICE"),

    # ── Invoice meta ───────────────────────────────────────────────────────
    (72, 685, 11, "Invoice Number: INV-2024-0099"),
    (72, 670, 11, "Invoice Date:   2024-12-01"),
    (72, 655, 11, "Due Date:       2024-12-31"),
    (72, 640, 11, "Payment Terms:  Net 30"),

    # ── Bill To ────────────────────────────────────────────────────────────
    (72,  608, 12, "Bill To:"),
    (72,  593, 11, "Global Ventures Inc."),
    (72,  579, 11, "Attn: Finance Department"),
    (72,  565, 11, "999 Corporate Blvd, Floor 22"),
    (72,  551, 11, "Chicago, IL  60601"),
    (72,  537, 11, "finance@globalventures.com"),

    # ── From ───────────────────────────────────────────────────────────────
    (350, 608, 12, "From:"),
    (350, 593, 11, "CloudInfra Partners LLC"),
    (350, 579, 11, "789 Data Center Way"),
    (350, 565, 11, "Austin, TX  78701"),
    (350, 551, 11, "invoices@cloudinfra.io"),
    (350, 537, 11, "EIN: 98-7654321"),

    # ── Line-item table header ──────────────────────────────────────────────
    (72,  505, 11, "Description"),
    (320, 505, 11, "Qty"),
    (370, 505, 11, "Unit Price"),
    (460, 505, 11, "Amount"),

    # ── Line items ─────────────────────────────────────────────────────────
    (72,  489, 11, "Cloud Infrastructure Setup (Enterprise)"),
    (320, 489, 11, "1"),
    (370, 489, 11, "$12,000.00"),
    (460, 489, 11, "$12,000.00"),

    (72,  474, 11, "Dedicated Server Nodes (24-month lease)"),
    (320, 474, 11, "4"),
    (370, 474, 11, "$3,500.00"),
    (460, 474, 11, "$14,000.00"),

    (72,  459, 11, "Security Audit & Compliance Review"),
    (320, 459, 11, "1"),
    (370, 459, 11, "$8,500.00"),
    (460, 459, 11, "$8,500.00"),

    (72,  444, 11, "24/7 Managed Operations - 12 months"),
    (320, 444, 11, "1"),
    (370, 444, 11, "$6,000.00"),
    (460, 444, 11, "$6,000.00"),

    (72,  429, 11, "Data Migration & Integration Services"),
    (320, 429, 11, "1"),
    (370, 429, 11, "$4,500.00"),
    (460, 429, 11, "$4,500.00"),

    # ── Totals ─────────────────────────────────────────────────────────────
    (370, 398, 11, "Subtotal:"),
    (460, 398, 11, "$45,000.00"),

    (370, 384, 11, "Tax (8.25%):"),
    (460, 384, 11, "$3,712.50"),

    (370, 366, 13, "TOTAL DUE:"),
    (460, 366, 13, "$48,712.50"),

    # ── Currency & banking ─────────────────────────────────────────────────
    (72, 335, 11, "Currency: USD"),
    (72, 321, 11, "Bank: Texas Capital Bank"),
    (72, 307, 11, "Account: 9876543210   Routing: 111000614"),

    # ── Footer note ────────────────────────────────────────────────────────
    (72, 280, 10, "Please include invoice number on all payments. Thank you for your business!"),
]


if __name__ == "__main__":
    Path("invoices").mkdir(exist_ok=True)

    out1 = Path("invoices") / "sample_invoice.pdf"
    out1.write_bytes(make_pdf(INVOICE))
    print(f"Created: {out1}")
    print(f"  Vendor:         Tech Solutions LLC")
    print(f"  Invoice number: INV-2024-0042")
    print(f"  Total:          USD $8,700.00  (below $10k — should pass clean)")

    out2 = Path("invoices") / "highvalue_invoice.pdf"
    out2.write_bytes(make_pdf(HIGHVALUE_INVOICE))
    print(f"Created: {out2}")
    print(f"  Vendor:         CloudInfra Partners LLC")
    print(f"  Invoice number: INV-2024-0099")
    print(f"  Total:          USD $48,712.50  (above $10k — should be flagged)")
