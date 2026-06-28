import csv
import io
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Union

# Allow running from the backend/ directory or as a module
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from categorizer import categorize

# Revolut exports dates as "YYYY-MM-DD HH:MM:SS" or plain "YYYY-MM-DD".
# We also handle European/US date variants found in other bank exports.
_DATE_FORMATS = [
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d %b %Y",
    "%b %d, %Y",
]

REQUIRED_COLUMNS = {"date", "description", "amount"}


def _parse_date(raw: str) -> str:
    raw = raw.strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"Unrecognised date format: {raw!r}")


def _parse_amount(raw: str) -> float:
    """Strip currency symbols / spaces, keep minus sign and decimal point."""
    cleaned = "".join(c for c in raw.strip() if c in "0123456789.-")
    return float(cleaned) if cleaned else 0.0


def parse_revolut_csv(source: Union[str, Path, io.IOBase]) -> list[dict]:
    """
    Read a Revolut CSV export and return a list of transaction dicts
    ready to POST to POST /transactions.

    Accepted column names (case-insensitive): Date, Description, Amount.
    Currency and Balance columns are ignored.
    Rows with a zero amount are skipped.
    """
    if isinstance(source, (str, Path)):
        with open(source, newline="", encoding="utf-8-sig") as fh:
            return _parse(fh)
    # file-like object — wrap in TextIOWrapper if bytes-mode
    if isinstance(source, (bytes, bytearray)):
        source = io.StringIO(source.decode("utf-8-sig"))
    return _parse(source)


def _parse(fh) -> list[dict]:
    reader = csv.DictReader(fh)

    if not reader.fieldnames:
        raise ValueError("CSV appears to be empty.")

    # Normalise header names so column lookup is case-insensitive
    norm = {h.strip().lower(): h for h in reader.fieldnames}
    missing = REQUIRED_COLUMNS - norm.keys()
    if missing:
        raise ValueError(
            f"CSV is missing required columns: {missing}. "
            f"Found: {list(norm.keys())}"
        )

    transactions = []
    for i, row in enumerate(reader, start=2):  # start=2: row 1 is header
        raw_amount_str = row.get(norm.get("amount", ""), "").strip()
        if not raw_amount_str:
            continue

        try:
            amount = _parse_amount(raw_amount_str)
        except ValueError:
            continue  # skip rows where amount can't be parsed

        if amount == 0.0:
            continue

        raw_date = row.get(norm.get("date", ""), "").strip()
        try:
            tx_date = _parse_date(raw_date)
        except ValueError as exc:
            raise ValueError(f"Row {i}: {exc}") from exc

        description = row.get(norm.get("description", ""), "").strip()

        transactions.append({
            "date": tx_date,
            "amount": abs(amount),
            "type": "expense" if amount < 0 else "income",
            "description": description,
            "category": categorize(description),
        })

    return transactions


if __name__ == "__main__":
    import json
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else None
    if not path:
        print("Usage: python csv_parser.py <file.csv>")
        sys.exit(1)

    results = parse_revolut_csv(path)
    print(json.dumps(results, indent=2))
    print(f"\nParsed {len(results)} transactions.")
