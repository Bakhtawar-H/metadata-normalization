"""Step 6 - Build the review sheet from the script's proposals.

One row per file per field: the file's current metadata, the proposed value and the
text evidence, with blank columns for the reviewer's decision.
Reads review/proposals_run2.csv and baseline.csv (never answer_key.csv).
Run from the project folder:  python3 scripts/03_review_sheet.py
"""
import csv

prop = list(csv.DictReader(open("review/proposals_run2.csv", encoding="utf-8-sig")))
base = {r["file"]: r for r in csv.DictReader(open("baseline.csv"))}

FIELDS = [  # (field, current value from the file's metadata, evidence column)
    ("title",             lambda b, f: b["title"], "first_text"),
    ("document_type",     lambda b, f: "",         "evidence_type"),
    ("issuing_body",      lambda b, f: "",         "evidence_body"),
    ("document_date",     lambda b, f: b["creationdate"][:10] + " (file creation date)", "evidence_date"),
    ("creator",           lambda b, f: (b["author"] + " (metadata author)") if b["author"] else "", "evidence_creator"),
    ("proposed_filename", lambda b, f: f,          None),
    ("metadata_problem",  lambda b, f: "",         None),
]
rows = []
for p in prop:
    b = base[p["identifier"]]
    for field, cur, ev in FIELDS:
        evidence = p[ev] if ev else ""
        if field == "creator":
            evidence = f"[source: {p['creator_source']}] {evidence}"
        rows.append({
            "identifier": p["identifier"], "field": field,
            "current_metadata": cur(b, p["identifier"]),
            "proposed_value": p[field], "evidence": evidence,
            "decision (accept/correct)": "", "corrected_value": "", "reviewer_notes": "",
            "minutes_spent (title row only)": "",
        })
with open("review/review_sheet.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print(f"Wrote review/review_sheet.csv: {len(rows)} rows ({len(prop)} files x {len(FIELDS)} fields)")
