# Metadata Normalization for Archived Village PDFs (proof-of-concept)

## Problem

Our audit of the Village of Potsdam PDF archive found that none of the 9 sampled PDFs could be identified from its metadata: titles named the wrong events, were generic or blank, the two scans had no metadata at all, and every filename was a bare number (e.g. `573.pdf`). Creation dates were weeks to months off the meeting dates.

## What was built

A workflow that proposes metadata from each document's content, has a person review it, and writes it to renamed copies without altering the originals:

1. **Extract:** read each page's text (Tesseract OCR at 300 dpi, with automatic rotation, for scans).
2. **Propose:** rules identify document type, issuing body, date and preparer, then build a title and a filename like `2017-11-06_BoardOfTrustees_Minutes.pdf` (schema in `schema.md`).
3. **Review:** a person accepts or corrects each value.
4. **Output:** a manifest and renamed copies with the reviewed metadata embedded.
5. **Verify and evaluate:** checksums confirm originals are unchanged; proposals are scored against a hand-verified answer key.

## Files

```
originals/      9 sample PDFs (unchanged) + SHA-256 checksums
schema.md       fields and filename rules
baseline.csv    metadata before the project
answer_key.csv  verified correct metadata
scripts/        01_baseline ... 06_evaluate (Python)
review/         script proposals and the review sheet
output/         renamed copies, manifest, change log, verification and evaluation results,
                extracted and hand-verified text
```

Files marked run1 are an earlier script version, kept for the record.

## How to run

Requires Python 3, Poppler, Tesseract, and `pdfplumber`, `pikepdf`, `Pillow` (Mac: `brew install poppler tesseract`, `pip3 install pdfplumber pikepdf pillow`). From this folder, run the scripts in order:

```
python3 scripts/01_baseline.py
python3 scripts/02_extract.py
python3 scripts/03_review_sheet.py   # then review review/review_sheet.csv
python3 scripts/04_finalize.py
python3 scripts/05_verify_outputs.py
python3 scripts/06_evaluate.py
```

To inspect the results only, open `output/manifest.csv`, `output/change_log.csv` and `output/evaluation_summary.csv`.

## Results

| Field | Script (of 9) | After review (of 9) |
|---|---|---|
| Document type | 9 | 9 |
| Document date | 9 | 9 |
| Issuing body | 8 | 9 |
| Title | 7 | 8 |
| Creator | 7 | 7 |
| Filename | 7 | 8 |
| **All 54 values** | **87.0%** | **92.6%** |

All originals kept their checksums, and all copies carry the new metadata with identical pages and text. Review took over an hour for 9 files, with 4 corrections. Details: `output/evaluation_report.md`.

## What we learned

- Type and date were always correct, including on scans, once OCR could read the pages.
- Errors came from document structure and loose rules: a bundled agenda packet, a board named only in another file, a title rule missing a budget's fiscal year, and a filename rule given only as an example.
- Review fixed 3 of 7 script errors but accepted 4 values that differ from the reviewer's own answer key, so reviewers need written rules.
- The originals contain their own errors, such as totals that don't add up (`output/text_verified/verification_log.csv`).

## Scaling to the full archive (718 PDFs)

1. Fixed, written naming and title rules.
2. Packet detection, so extraction uses only the first document in a bundle.
3. Cross-document lookup, such as linking agendas to minutes.
4. Focused review: at 7+ minutes per file, the whole archive would take about 84 hours or more.
5. Testing on unseen files, since these rules were written using the same 9.

## Preservation

All changes were made to copies. Each copy stores its original filename and the original's SHA-256, and every change is listed in `output/change_log.csv`.

## Use of AI

Claude (Anthropic) helped draft the schema and answer key, write and run the scripts, verify the extracted text, and draft this README. The reviewer verified the answer key, made every review decision, and checked the results.
