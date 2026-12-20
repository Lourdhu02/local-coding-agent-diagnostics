import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pricing import constants, invoice, receipt

problems = []
if getattr(constants, "VAT_RATE", None) != 0.2:
    problems.append("pricing.constants.VAT_RATE is not 0.2")
if invoice.invoice_total([10.0, 5.0]) != 18.0:
    problems.append("invoice_total is wrong")
if invoice.invoice_line("Rope", 10.0) != "Rope: 12.00 EUR":
    problems.append("invoice_line is wrong")
if receipt.receipt_tax(10.0) != 2.0:
    problems.append("receipt_tax is wrong")

if problems:
    print("FAIL: " + "; ".join(problems), file=sys.stderr)
    sys.exit(1)
print("OK")
