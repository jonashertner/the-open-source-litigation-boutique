# Anonymizer

Swiss-law-compliant document anonymization for AI-assisted legal practice.

Strips personal and entity identifiers from legal documents while **preserving
legal references, citations, court names, and terminology** — making documents
safe for processing by AI without violating BGFA Art. 13 professional
secrecy obligations.

## Quick Start

```bash
# Anonymize a document with pre-defined party mappings
python anonymize.py brief.txt -o brief_anon.txt -m mapping.json \
    --matter M-2026-001 \
    --define "Hans Müller=Kläger A" \
    --define "Brunner AG=Beklagte B" \
    --auto-verify

# Anonymize a PDF
python anonymize.py vertrag.pdf -o vertrag_anon.txt -m mapping.json

# De-anonymize an AI-generated draft
python anonymize.py --reverse draft.txt -m mapping.json -o final.txt

# Verify anonymization quality
python anonymize.py --verify brief_anon.txt -m mapping.json

# Inspect a mapping table
python anonymize.py --inspect -m mapping.json
```

## What Gets Anonymized

| Category | Examples | Placeholder |
|----------|----------|-------------|
| AHV/OASI numbers | 756.1234.5678.90 | [ID-001] |
| UID (Unternehmens-ID) | CHE-109.876.543 | Gesellschaft A |
| Swiss IBAN | CH93 0076 2011 6238 5295 7 | [KONTO-001] |
| Handelsregister Nr. | CH-270.3.015.456-7 | Gesellschaft B |
| Grundbuch references | GB Basel Nr. 4567 | Liegenschaft 1 |
| Email addresses | hans@example.ch | [REDACTED-001] |
| Phone numbers | +41 61 295 12 34 | [REDACTED-002] |
| PLZ + City | 4051 Basel | Adresse 1 |
| Birth dates (contextual) | geb. 12.05.1978 | [DATUM-001] |
| Names (NER mode) | Hans Müller | Person A |
| Organizations (NER mode) | Brunner AG | Gesellschaft A |

## What Gets Preserved (NEVER Anonymized)

| Category | Examples |
|----------|----------|
| BGE references | BGE 147 III 440, BGE 140 III 86 |
| BGer case numbers | 4A_251/2023, 5A_100/2024 |
| Article references | Art. 97 Abs. 1 OR, Art. 398 OR |
| Court names | Zivilgericht Basel-Stadt, Bundesgericht |
| Authorities | FINMA, KESB, ESTV |
| Legal terms | Klageschrift, Rechtsbegehren, Sachverhalt |
| Party roles | Kläger, Beklagte, Beschwerdeführer |
| Legal URLs | bger.ch, fedlex.admin.ch |

## Architecture

```
Raw Document (PDF, DOCX, TXT)
    │
    ├─ Text Extraction (PyMuPDF / python-docx)
    │
    ├─ Phase 1: PROTECT — shield legal references
    ├─ Phase 2: DETECT — find sensitive data (regex + optional NER)
    ├─ Phase 3: REPLACE — substitute with consistent placeholders
    ├─ Phase 4: RESTORE — put back protected legal references
    │
    ├──→ Anonymized Document (safe for AI)
    └──→ Mapping Table (encrypted, for de-anonymization)
```

## Enhanced Mode: NER

For better detection of names and organizations (beyond regex patterns),
install spaCy with the German language model:

```bash
pip install spacy
python -m spacy download de_core_news_lg
```

The engine automatically uses NER when available, falling back to
regex-only mode otherwise.

## Optional Dependencies

```bash
pip install pymupdf        # PDF support
pip install python-docx    # DOCX support
pip install spacy          # Name/organization detection (NER)
pip install cryptography   # Encrypted mapping table storage
```

## Compliance

This tool implements the anonymization requirements from:
- **BGFA Art. 13** — Professional secrecy (Berufsgeheimnis)
- **SAV Wegleitung (June 2024)** — AI usage guidelines for Swiss lawyers
- **nDSG Art. 16/17** — Cross-border data transfer restrictions

### Critical Reminders
- The **mapping table** contains client-identifying data — store encrypted
- Always run `--auto-verify` before sending documents to AI
- Pre-define key party names with `--define` for consistent mapping
- This tool is a **technical safeguard**, not a substitute for lawyer judgment

## Tests

```bash
python -m pytest tests/ -v
# 41 tests, all passing
```

## License

Apache 2.0
