# Metadata schema (decided 2026-11-29)

Based on Dublin Core. One record per original PDF.

| Field | Rule | Example (573.pdf) |
|---|---|---|
| identifier | Original filename, unchanged | 573.pdf |
| title | Body + meeting type + document type + date, from the document's content | Board of Trustees Regular Meeting Minutes, November 6, 2017 |
| document_type | Controlled list: Agenda; Minutes; Budget; Agenda and Village Activity Documents | Minutes |
| issuing_body | Controlled list: Board of Trustees; Zoning Board of Appeals; Village of Potsdam | Board of Trustees |
| document_date | Meeting or adoption date stated in the content, YYYY-MM-DD (not the file's creation date) | 2017-11-06 |
| metadata_creation_date | Creation date stored in the file's embedded metadata (from baseline.csv), kept for comparison with document_date; not corrected | 2017-11-21 |
| creator | Person who prepared the document as stated in its content (e.g. "Respectfully submitted", "Minutes prepared by"). If the content names no one, use the embedded metadata Author. If neither exists, "Not stated" | Lori S. Queor, Village Clerk |
| creator_source | Where creator came from: document, metadata, or none | document |
| proposed_filename | `date_Body_Type.pdf` in CamelCase. A file holding two meetings gets a suffix, e.g. `_HearingAndMeeting`. The agenda packet uses the type `AgendaAndVillageActivityDocuments`. | 2017-11-06_BoardOfTrustees_Minutes.pdf |
| metadata_problem | What is wrong with the file's current embedded metadata (from baseline.csv) | Title names a January 2014 expenditure resolution, not this meeting; subject and keywords missing |
