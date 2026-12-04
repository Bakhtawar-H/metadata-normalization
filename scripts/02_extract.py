"""Step 5 - Propose normalized metadata for each PDF from its own content.  (RUN 2)

Changes from run 1 (frozen as scripts/02_extract_run1.py), both general, not file-specific:
  A. Bug fix: the "Minutes prepared by" search is now case-insensitive.
  B. OCR improvement: scanned pages are rendered at 300 dpi (was 200), and each page's
     orientation is detected with Tesseract OSD and corrected before OCR, so pages
     printed sideways can be read.
Output: review/proposals_run2.csv and output/text_run2/ (run 1 outputs are untouched).
OCR results are cached in output/ocr_cache_run2/ so a long run can be resumed.

For every PDF in originals/:
  1. Get the text of each page with pdftotext; if a page has no text layer,
     render it with pdftoppm and read it with Tesseract OCR.
  2. Apply general rules (see schema.md) to propose document_type, issuing_body,
     meeting type, document_date, creator, title and proposed_filename.
  3. Describe what is wrong with the current embedded metadata (baseline.csv).
Writes review/proposals_run2.csv (one row per file, with the text evidence for each
value) and saves the extracted text in output/text/ for inspection.

The script never reads answer_key.csv and never modifies the originals.
Run from the project folder:  python3 scripts/02_extract.py
"""
import csv, re, subprocess, tempfile
from datetime import datetime
from pathlib import Path

ORIG, TEXT_DIR = Path("originals"), Path("output/text_run2")
CACHE = Path("output/ocr_cache_run2"); CACHE.mkdir(parents=True, exist_ok=True)
TEXT_DIR.mkdir(parents=True, exist_ok=True)
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE_WORDS = re.compile(rf"\b({MONTHS})\s+(\d{{1,2}}),?\s+(\d{{4}})", re.I)
DATE_NUM = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")

# ---------- text extraction ----------
def page_count(pdf):
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))

def page_text(pdf, p):
    """Return (text, method) for page p (1-based)."""
    t = subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), str(pdf), "-"],
                       capture_output=True, text=True).stdout
    if len(t.strip()) >= 50:
        return t, "text layer"
    cache = CACHE / f"{pdf.stem}_p{p}.txt"
    if cache.exists():
        return cache.read_text(), "OCR"
    with tempfile.TemporaryDirectory() as tmp:
        img = Path(tmp) / "page"
        subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", "300", "-gray",
                        "-png", "-singlefile", str(pdf), str(img)], check=True)
        png = f"{img}.png"
        # detect orientation; rotate only when Tesseract is reasonably confident
        osd = subprocess.run(["tesseract", png, "-", "--psm", "0"], capture_output=True, text=True).stdout
        rot = re.search(r"Rotate:\s*(\d+)", osd); conf = re.search(r"Orientation confidence:\s*([\d.]+)", osd)
        if rot and conf and int(rot.group(1)) != 0 and float(conf.group(1)) >= 5:
            from PIL import Image
            Image.open(png).rotate(-int(rot.group(1)), expand=True).save(png)
        t = subprocess.run(["tesseract", png, "-"], capture_output=True, text=True).stdout
    cache.write_text(t)
    return t, "OCR"

def flat(s):
    return re.sub(r"\s+", " ", s).strip()

# ---------- rules ----------
def find_date(text):
    """First full date in the text -> (YYYY-MM-DD, matched words)."""
    best = None
    for m in DATE_WORDS.finditer(text):
        try:
            d = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%B %d %Y")
            best = (m.start(), d, m.group(0)); break
        except ValueError:
            continue
    for m in DATE_NUM.finditer(text):
        try:
            d = datetime(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            continue
        if best is None or m.start() < best[0]:
            best = (m.start(), d, m.group(0))
        break
    return (best[1].strftime("%Y-%m-%d"), best[2]) if best else ("", "")

def find_body(head):
    for body, pat in [("Zoning Board of Appeals", r"zoning board of appeals"),
                      ("Planning Board", r"planning board"),
                      ("Board of Trustees", r"board of trustees|village board")]:
        if re.search(pat, head, re.I):
            return body, re.search(pat, head, re.I).group(0)
    m = re.search(r"village of potsdam", head, re.I)
    return ("Village of Potsdam", m.group(0)) if m else ("", "")

def find_type(head):
    if re.search(r"general fund|\bbudget\b", head, re.I):
        return "Budget", re.search(r"general fund|\bbudget\b", head, re.I).group(0)
    m = re.search(r"\bagenda\b", head, re.I)
    if m and m.start() < 40:
        return "Agenda", m.group(0)
    m = re.search(r"was held on|convened:|members present", head, re.I)
    if m:
        return "Minutes", m.group(0)
    return "", ""

def find_meeting_types(text, head):
    """Meeting types named in the headings/opening sentence, in order."""
    found = []
    for name, pat in [("Executive Session", r"executive session"),
                      ("Public Hearing", r"public hearing"),
                      ("Special Meeting", r"special meeting"),
                      ("Annual Meeting", r"annual meeting"),
                      ("Regular Meeting", r"regular meeting")]:
        if re.search(pat, head, re.I):
            found.append(name)
    # a second meeting heading later in the document (e.g. hearing + regular meeting)
    for line in text.splitlines():
        l = line.strip()
        if l.isupper() and re.fullmatch(r"(PUBLIC HEARING|REGULAR MEETING|SPECIAL MEETING)", l):
            nm = l.title()
            if nm not in found:
                found.append(nm)
    return found

def is_packet(pages):
    """Agenda followed by pages that are not agenda pages."""
    heads = [flat(t)[:80].lower() for t, _ in pages]
    if not heads or "agenda" not in heads[0]:
        return False
    last_agenda = max(i for i, h in enumerate(heads) if "agenda" in h)
    return last_agenda < len(heads) - 1 and len(heads) - last_agenda - 1 >= 2

def find_creator(full_text, meta_author):
    m = re.search(r"(?i:minutes prepared by)\s+([A-Z][\w.]+(?:\s+[A-Z][\w.]+){1,2})", full_text)
    if m:
        return m.group(1), "document", m.group(0)
    m = re.search(r"Respectfully submitted,?\s*\n\s*([A-Z][^\n]+?)\s*\n\s*([A-Z][^\n]+)", full_text)
    if m:
        return f"{flat(m.group(1))}, {flat(m.group(2))}", "document", flat(m.group(0))
    m = re.search(r"Signed[^\n]*\n?\s*([A-Z][A-Za-z.]+\s+[A-Z]\.?\s*[A-Z][a-z]+)\s*\n\s*(Village \w+)", full_text)
    if m:
        return f"{flat(m.group(1))}, {flat(m.group(2))}", "document", flat(m.group(0))
    if meta_author:
        return meta_author, "metadata", f"metadata Author: {meta_author}"
    return "Not stated", "none", ""

def camel(s):
    return "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", s) if w)

def human_date(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{d.strftime('%B')} {d.day}, {d.year}"

def metadata_problems(base, full_text, proposed):
    probs = []
    title = base["title"].strip()
    if not title:
        probs.append("No title")
    else:
        years = set(re.findall(r"\b(19|20)\d{2}\b", title))
        tyears = re.findall(r"\b(?:19|20)\d{2}\b", title)
        if tyears and proposed["document_date"] and not any(y == proposed["document_date"][:4] for y in tyears):
            probs.append(f"Title names a different year ({', '.join(sorted(set(tyears)))}) from the document")
        elif not DATE_WORDS.search(title) and not DATE_NUM.search(title):
            probs.append(f"Title has no date (\"{title[:60]}\")")
    if not base["author"]:
        probs.append("No author")
    elif proposed["creator_source"] == "document" and base["author"].split()[-1].lower() not in proposed["creator"].lower():
        probs.append(f"Author ({base['author']}) differs from the preparer named in the document")
    if not base["subject"]:
        probs.append("No subject")
    if not base["keywords"]:
        probs.append("No keywords")
    else:
        missing = [k for k in re.split(r"[,;\s]+", base["keywords"]) if k and k.lower() not in full_text.lower()]
        if missing:
            probs.append(f"Keywords not found in text: {', '.join(missing)}")
    if not base["producer"] and not base["creator"]:
        probs.append("No creator/producer software recorded")
    return "; ".join(probs)

# ---------- main ----------
baseline = {r["file"]: r for r in csv.DictReader(open("baseline.csv"))}
rows = []
for pdf in sorted(ORIG.glob("*.pdf"), key=lambda p: int(p.stem)):
    n = page_count(pdf)
    pages = [page_text(pdf, p) for p in range(1, n + 1)]
    full = "\n".join(t for t, _ in pages)
    (TEXT_DIR / f"{pdf.stem}.txt").write_text(
        "\n".join(f"===== page {i} ({m}) =====\n{t}" for i, (t, m) in enumerate(pages, 1)))
    method = "OCR" if any(m == "OCR" for _, m in pages) else "text layer"
    head = flat(pages[0][0])[:400]

    dtype, ev_type = find_type(head)
    if dtype == "Agenda" and is_packet(pages):
        dtype, ev_type = "Agenda and Village Activity Documents", ev_type + " + non-agenda pages after the agenda"
    body, ev_body = find_body(head)
    if dtype == "Budget" and body in ("", "Board of Trustees"):
        body, ev_body = "Village of Potsdam", ev_body or "budget (no board named)"
    date, ev_date = find_date(head)
    mtypes = find_meeting_types(full, head) if dtype != "Budget" else []
    creator, csrc, ev_creator = find_creator(full, baseline[pdf.name]["author"])

    # title and filename
    if dtype == "Budget":
        title = f"{body} Budget, adopted {human_date(date)}" if date else f"{body} Budget"
    else:
        mt = " and ".join(mtypes)
        title = f"{body} {mt} {dtype}".replace("  ", " ").strip()
        title = f"{title}, {human_date(date)}" if date else title
    suffix = "_" + "And".join(camel(m.replace(" Meeting", "")) for m in mtypes) if len(mtypes) > 1 else ""
    filename = f"{date}_{camel(body)}_{camel(dtype)}{suffix}.pdf" if date and body and dtype else ""

    proposed = {"document_date": date, "creator": creator, "creator_source": csrc}
    rows.append({
        "identifier": pdf.name, "text_method": method,
        "title": title, "document_type": dtype, "issuing_body": body,
        "meeting_type": " and ".join(mtypes), "document_date": date,
        "metadata_creation_date": baseline[pdf.name]["creationdate"][:10],
        "creator": creator, "creator_source": csrc, "proposed_filename": filename,
        "metadata_problem": metadata_problems(baseline[pdf.name], full, proposed),
        "evidence_type": ev_type, "evidence_body": ev_body, "evidence_date": ev_date,
        "evidence_creator": ev_creator, "first_text": head[:160],
    })

with open("review/proposals_run2.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print(f"Wrote review/proposals_run2.csv for {len(rows)} files")
