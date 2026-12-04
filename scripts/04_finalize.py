"""Step 7 - Produce the final metadata and renamed copies.

1. Final value of each field = the reviewer's corrected value if the decision is
   "correct", otherwise the script's proposed value (review/review_sheet.csv).
2. Writes output/manifest.csv and output/manifest.json (Dublin Core-based schema).
3. Copies each original into output/renamed/<proposed_filename> and embeds the final
   Title, Author (creator), Subject and Keywords, plus XMP (dc:identifier = original
   filename, dc:source = original's SHA-256). Page content is not touched.
4. Writes output/change_log.csv (old vs new embedded metadata).
The originals in originals/ are only read, never written.
Run from the project folder:  python3 scripts/04_finalize.py
"""
import csv, json, hashlib, shutil
from pathlib import Path
import pikepdf

ORIG, OUT = Path("originals"), Path("output/renamed")
OUT.mkdir(parents=True, exist_ok=True)
review = list(csv.DictReader(open("review/review_sheet.csv", encoding="utf-8-sig")))
base = {r["file"]: r for r in csv.DictReader(open("baseline.csv"))}
prop = {r["identifier"]: r for r in csv.DictReader(open("review/proposals_run2.csv", encoding="utf-8-sig"))}

final = {}
for r in review:
    v = r["corrected_value"] if r["decision (accept/correct)"].strip().lower() == "correct" else r["proposed_value"]
    final.setdefault(r["identifier"], {"identifier": r["identifier"]})[r["field"]] = v

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest, changes = [], []
for f in sorted(final, key=lambda x: int(x.split(".")[0])):
    m = final[f]
    m["metadata_creation_date"] = base[f]["creationdate"][:10]
    m["creator_source"] = prop[f]["creator_source"]
    m["original_sha256"] = sha(ORIG / f)
    subject = f"{m['document_type']} of the {m['issuing_body']}, {m['document_date']}"
    keywords = "; ".join(dict.fromkeys(["Village of Potsdam", m["issuing_body"], m["document_type"], m["document_date"]]))
    dst = OUT / m["proposed_filename"]
    shutil.copy2(ORIG / f, dst)
    with pikepdf.open(dst, allow_overwriting_input=True) as pdf:
        pdf.docinfo["/Title"] = m["title"]
        if m["creator"] and m["creator"] != "Not stated":
            pdf.docinfo["/Author"] = m["creator"]
        pdf.docinfo["/Subject"] = subject
        pdf.docinfo["/Keywords"] = keywords
        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            meta.load_from_docinfo(pdf.docinfo)
            meta["dc:identifier"] = f
            meta["dc:source"] = f"originals/{f} sha256:{m['original_sha256']}"
        pdf.save(dst)
    m["renamed_copy"] = str(dst)
    m["renamed_copy_sha256"] = sha(dst)
    manifest.append(m)
    b = base[f]
    for fld, old, new in [("Title", b["title"], m["title"]), ("Author", b["author"], m["creator"] if m["creator"] != "Not stated" else b["author"]),
                          ("Subject", b["subject"], subject), ("Keywords", b["keywords"], keywords), ("Filename", f, m["proposed_filename"])]:
        changes.append({"identifier": f, "field": fld, "before": old, "after": new})

cols = ["identifier", "title", "document_type", "issuing_body", "document_date", "metadata_creation_date",
        "creator", "creator_source", "proposed_filename", "metadata_problem", "original_sha256",
        "renamed_copy", "renamed_copy_sha256"]
with open("output/manifest.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(manifest)
json.dump(manifest, open("output/manifest.json", "w"), indent=2, ensure_ascii=False)
with open("output/change_log.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["identifier", "field", "before", "after"]); w.writeheader(); w.writerows(changes)
print(f"Wrote manifest for {len(manifest)} files and {len(manifest)} renamed copies in {OUT}")
