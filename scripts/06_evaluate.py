"""Step 8 - Evaluate the script's proposals (and the final reviewed metadata)
against the reviewer-verified answer key.

A field counts as correct only if it matches the answer key exactly, ignoring
case, surrounding spaces and date format. Writes output/evaluation_detail.csv
(one row per file per field) and output/evaluation_summary.csv (accuracy per field).
"""
import csv, datetime

def norm(v, field):
    v = (v or "").strip()
    if field == "document_date" and "/" in v:
        v = datetime.datetime.strptime(v, "%m/%d/%y").strftime("%Y-%m-%d")
    return v.lower()

FIELDS = ["title", "document_type", "issuing_body", "document_date", "creator", "proposed_filename"]
key = {r["identifier"]: r for r in csv.DictReader(open("answer_key.csv", encoding="utf-8-sig"))}
prop = {r["identifier"]: r for r in csv.DictReader(open("review/proposals_run2.csv", encoding="utf-8-sig"))}
final = {r["identifier"]: r for r in csv.DictReader(open("output/manifest.csv", encoding="utf-8-sig"))}

detail = []
for f in sorted(key, key=lambda x: int(x.split(".")[0])):
    for fld in FIELDS:
        k, p, fi = key[f][fld], prop[f][fld], final[f][fld]
        detail.append({"identifier": f, "field": fld, "answer_key": k,
                       "script_proposal": p, "script_correct": norm(p, fld) == norm(k, fld),
                       "final_after_review": fi, "final_correct": norm(fi, fld) == norm(k, fld)})
with open("output/evaluation_detail.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(detail[0].keys())); w.writeheader(); w.writerows(detail)

summary = []
for fld in FIELDS + ["ALL FIELDS"]:
    rs = [d for d in detail if fld == "ALL FIELDS" or d["field"] == fld]
    summary.append({"field": fld, "files": len(rs) if fld != "ALL FIELDS" else f"{len(rs)} field values",
                    "script_correct": sum(d["script_correct"] for d in rs),
                    "script_accuracy_%": round(100 * sum(d["script_correct"] for d in rs) / len(rs), 1),
                    "final_correct_after_review": sum(d["final_correct"] for d in rs),
                    "final_accuracy_%": round(100 * sum(d["final_correct"] for d in rs) / len(rs), 1)})
with open("output/evaluation_summary.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(summary[0].keys())); w.writeheader(); w.writerows(summary)
for s in summary: print(s)
print("\nScript errors:")
for d in detail:
    if not d["script_correct"]: print(f" {d['identifier']} {d['field']}: proposed '{d['script_proposal']}' | key '{d['answer_key']}' | final ok: {d['final_correct']}")
print("\nFinal values that differ from the answer key:")
for d in detail:
    if not d["final_correct"]: print(f" {d['identifier']} {d['field']}: final '{d['final_after_review']}' | key '{d['answer_key']}'")
