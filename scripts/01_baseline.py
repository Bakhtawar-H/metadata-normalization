"""Step 2 - Record the baseline (current) metadata of the original PDFs.

Reads each PDF in originals/ with `pdfinfo` (Poppler) and writes baseline.csv.
Read-only: the original files are never modified.
Run from the project folder:  python3 scripts/01_baseline.py
"""
import csv, re, subprocess
from pathlib import Path

ORIG = Path("originals")
FIELDS = ["Title", "Author", "Subject", "Keywords", "Creator", "Producer",
          "CreationDate", "ModDate", "Pages"]

rows = []
for pdf in sorted(ORIG.glob("*.pdf"), key=lambda p: int(p.stem)):
    info = subprocess.run(["pdfinfo", "-isodates", str(pdf)],
                          capture_output=True, text=True, check=True).stdout
    row = {"file": pdf.name}
    for f in FIELDS:
        m = re.search(rf"^{f}:\s*(.*)$", info, re.M)
        row[f.lower()] = m.group(1).strip() if m else ""
    rows.append(row)

with open("baseline.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["file"] + [f.lower() for f in FIELDS])
    w.writeheader(); w.writerows(rows)
print(f"Wrote baseline.csv for {len(rows)} files")
