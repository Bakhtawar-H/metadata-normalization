# Evaluation (step 8)

Script proposals (`review/proposals_run2.csv`) and the final reviewed metadata (`output/manifest.csv`) were compared with the reviewer-verified answer key (`answer_key.csv`). A field counts as correct only on an exact match (ignoring case, spaces and date format). Produced by `scripts/06_evaluate.py`; full detail in `evaluation_detail.csv`.

## Accuracy

| Field | Script correct (of 9) | Final after review (of 9) |
|---|---|---|
| Document type | 9 (100%) | 9 (100%) |
| Document date | 9 (100%) | 9 (100%) |
| Issuing body | 8 (89%) | 9 (100%) |
| Title | 7 (78%) | 8 (89%) |
| Creator | 7 (78%) | 7 (78%) |
| Proposed filename | 7 (78%) | 8 (89%) |
| **All 54 field values** | **47 (87.0%)** | **50 (92.6%)** |

Review effort: 4 corrections out of 63 field decisions; total review time estimated at over 1 hour for 9 files (not timed per file).

## Why the script was wrong (7 errors)

| File | Field | Cause | Fixed in review? |
|---|---|---|---|
| 897.pdf | Issuing body, title, filename | **Information is outside the document.** The agenda template names only "Village of Potsdam"; the Board of Trustees is named in the hearing minutes (912.pdf). The title also lacked the hearing topic. | Yes |
| 261.pdf | Creator | **Bundled packet.** The script took "Respectfully submitted, Lori S. Queor" from the draft minutes attached on page 8, not from the agenda. | No (reviewer kept the proposed value) |
| 352.pdf | Title | **Generic title rule.** The rule produced "Village of Potsdam Budget, adopted April 25, 2016" and left out the fiscal year. Not wrong, but less specific than the answer key. | No (accepted) |
| 20.pdf | Filename | **Underspecified naming rule.** The schema gave the two-meeting suffix only as an example, producing three versions: answer key `_HearingAndMeeting`, script `_PublicHearingAndRegular`, reviewer `_PublicHearingAndRegularMeeting`. | Changed, but to a third version |
| 945.pdf | Creator | **Two valid answers in the document.** The signature line says "Village Clerk"; the attendance list says "Village Clerk/Registrar". Strict matching counts this as an error. | No (accepted) |

## What the results show

- **Reliable when the facts are on page 1:** document type and date were 100% correct, including on the two scans, once the OCR could read the pages (higher resolution and automatic rotation in run 2).
- **Failures come from document structure and rules, not reading:** packets, information stored in another document, and naming rules that left room for interpretation.
- **Review caught 3 of 7 errors and kept 4.** In each kept case the reviewer accepted a value that differs from their own verified answer key, which shows that review needs written rules and a checklist, not only judgement.
- **Preservation was verified:** all 9 originals kept their step 1 checksums; all 9 copies carry the new metadata with identical pages and text (`verification_step7.csv`).

## What scaling to the full archive would need

1. **Fixed, written naming and title rules** (exact suffixes; what a budget title must include), so script and reviewer apply the same standard.
2. **Packet detection** that limits creator and title extraction to the first document in a bundled file.
3. **Cross-document lookup** (for example, linking an agenda to its minutes by date) for facts a template leaves out.
4. **Reviewer time:** at the estimated 7+ minutes per file, reviewing all 718 files would take roughly 84 hours or more. Reviewing only low-confidence fields would cut this.
5. **Limits of this test:** 9 files, and the rules were written while looking at the same files, so accuracy on unseen documents is likely lower.
