"""Step 7 check - verify the outputs.

For every file: (a) the original's SHA-256 still matches originals/checksums_sha256.csv,
(b) pdfinfo on the renamed copy shows the final Title/Author/Subject/Keywords,
(c) the copy has the same page count and identical text (pdftotext) as the original,
(d) page 1 renders to identical pixels in both files.
Writes output/verification_step7.csv.
"""
import csv, hashlib, re, subprocess, tempfile
from pathlib import Path

sums = {r["file"]: r["sha256_copy_originals"] for r in csv.DictReader(open("originals/checksums_sha256.csv"))}
man = list(csv.DictReader(open("output/manifest.csv", encoding="utf-8-sig")))
info = lambda p: subprocess.run(["pdfinfo", p], capture_output=True, text=True).stdout
field = lambda i, k: (re.search(rf"^{k}:\s*(.*)$", i, re.M) or [None, ""])[1].strip()
text = lambda p: subprocess.run(["pdftotext", p, "-"], capture_output=True, text=True).stdout
def page1(p):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-r", "50", "-png", "-singlefile", p, f"{t}/x"], check=True)
        return hashlib.sha256(Path(f"{t}/x.png").read_bytes()).hexdigest()
rows = []
for m in man:
    o, c = f"originals/{m['identifier']}", m["renamed_copy"]
    io, ic = info(o), info(c)
    r = {"identifier": m["identifier"], "renamed_copy": Path(c).name,
         "original_unchanged": hashlib.sha256(Path(o).read_bytes()).hexdigest() == sums[m["identifier"]],
         "title_embedded": field(ic, "Title") == m["title"],
         "author_embedded": field(ic, "Author") == (m["creator"] if m["creator"] != "Not stated" else field(io, "Author")),
         "subject_set": bool(field(ic, "Subject")), "keywords_set": bool(field(ic, "Keywords")),
         "same_page_count": field(io, "Pages") == field(ic, "Pages"),
         "same_text": text(o) == text(c), "page1_pixels_identical": page1(o) == page1(c)}
    r["all_checks_pass"] = all(v for k, v in r.items() if isinstance(v, bool))
    rows.append(r)
with open("output/verification_step7.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows: print(r["identifier"], "PASS" if r["all_checks_pass"] else "FAIL", {k: v for k, v in r.items() if v is False})
