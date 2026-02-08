"""
Litigation Anonymizer
=====================
Swiss-law-compliant document anonymization for legal professionals.

Strips personal identifiers (names, AHV numbers, IBANs, addresses, etc.)
while preserving legal references (BGE citations, article references,
court names). Supports PDF, DOCX, TXT, and Markdown input.

Quick start:
    from anonymizer import AnonymizationEngine, MappingTable

    mapping = MappingTable(matter_id="M-2026-001")
    engine = AnonymizationEngine()
    result = engine.anonymize("Hans Müller klagte ...", mapping)
    print(result.text)  # "Person A klagte ..."
"""

__version__ = "0.2.0"

from anonymizer.engine import AnonymizationEngine, AnonymizationResult, Detection
from anonymizer.mapping import MappingTable, MappingEntry
from anonymizer.extract import extract_text

__all__ = [
    "AnonymizationEngine",
    "AnonymizationResult",
    "Detection",
    "MappingTable",
    "MappingEntry",
    "extract_text",
    "deanonymize",
]


def deanonymize(text: str, mapping: MappingTable) -> str:
    """
    Replace all placeholders with their original values.

    Strategy: Replace longest placeholders first to avoid partial
    replacement issues (e.g., "Gesellschaft AB" before "Gesellschaft A").
    """
    result = text
    entries_sorted = sorted(
        mapping.entries.values(),
        key=lambda e: len(e.placeholder),
        reverse=True,
    )
    for entry in entries_sorted:
        result = result.replace(entry.placeholder, entry.original)
    return result
