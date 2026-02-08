"""
Swiss Legal Document Anonymizer — Test Suite
===============================================
Tests the anonymization engine against realistic Swiss legal documents.
All test data is fictional — no real client information.

Run: python -m pytest tests/test_anonymizer.py -v
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import pytest
from anonymizer.engine import AnonymizationEngine
from anonymizer.mapping import MappingTable
from anonymizer import deanonymize


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def engine():
    """Create an engine in regex-only mode (no spaCy dependency for tests)."""
    return AnonymizationEngine(jurisdiction="ch", use_ner=False)


@pytest.fixture
def mapping():
    return MappingTable(matter_id="M-2026-TEST")


# Realistic Swiss legal document excerpts (all fictional)

SAMPLE_KLAGESCHRIFT = """
KLAGESCHRIFT

An das Zivilgericht Basel-Stadt
Bäumleingasse 1, 4001 Basel

In Sachen

Hans Rudolf Müller, geb. 12.05.1978, wohnhaft Schneidergasse 14,
4051 Basel, AHV-Nr. 756.1234.5678.90,

Kläger,

vertreten durch Rechtsanwalt Dr. Jonas Hertner, Advokat,
Freie Strasse 42, 4001 Basel

gegen

Brunner Immobilien AG, CHE-109.876.543, Aeschenvorstadt 71,
4002 Basel, vertreten durch den Verwaltungsrat,

Beklagte,

betreffend Forderung (Streitwert: CHF 350'000.--)

I. RECHTSBEGEHREN

1. Die Beklagte sei zu verpflichten, dem Kläger CHF 350'000.-- nebst
   Zins zu 5% seit 15. März 2025 zu bezahlen.
2. Unter Kosten- und Entschädigungsfolgen zulasten der Beklagten.

II. SACHVERHALT

1. Der Kläger schloss am 10. Januar 2024 mit der Beklagten einen
   Mäklervertrag gemäss Art. 412 ff. OR betreffend die Liegenschaft
   GB Basel Nr. 4567, Parzelle 890 (Schneidergasse 14, 4051 Basel).

2. Die Beklagte überwies am 20. Februar 2024 einen Betrag von
   CHF 50'000.-- auf das Konto des Klägers bei der Basler Kantonalbank,
   IBAN CH93 0076 2011 6238 5295 7.

3. Gemäss BGE 147 III 440 E. 3.1 ist der Mäkler zur Herausgabe des
   Provisionsüberschusses verpflichtet, wenn die Provision den
   vereinbarten Rahmen übersteigt (vgl. auch 4A_251/2023 E. 4.2).

III. RECHTLICHE BEGRÜNDUNG

Die Haftung der Beklagten ergibt sich aus Art. 97 Abs. 1 OR i.V.m.
Art. 398 Abs. 2 OR. Nach bundesgerichtlicher Rechtsprechung
(BGE 140 III 86 E. 5) haftet der Auftragnehmer für jede
Sorgfaltspflichtverletzung.

Kontakt des Klägers: hans.mueller@bluewin.ch, +41 61 295 12 34.
"""

SAMPLE_VERTRAG = """
AKTIONÄRBINDUNGSVERTRAG

zwischen

1. Fritz Schneider, geboren am 03.07.1965,
   Hauptstrasse 22, CH-4153 Reinach BL
   (nachfolgend "Aktionär A")

2. Maria Kowalski-Weber, geboren am 22.11.1980,
   Rue du Marché 5, 1204 Genève
   (nachfolgend "Aktionärin B")

3. GlobalTech Solutions GmbH, CHE-234.567.891,
   c/o Treuhand Müller, Bahnhofstrasse 10, 8001 Zürich
   (nachfolgend "Aktionärin C")

betreffend die

Schneider & Kowalski Holding AG, CHE-345.678.912,
eingetragen im Handelsregister des Kantons Basel-Stadt unter
CH-270.3.015.456-7
(nachfolgend die "Gesellschaft")
"""


# ============================================================
# TESTS: PATTERN DETECTION
# ============================================================

class TestPatternDetection:
    """Test that Swiss-specific patterns are correctly detected."""

    def test_ahv_number_detected(self, engine, mapping):
        text = "AHV-Nr. 756.1234.5678.90 des Versicherten"
        result = engine.anonymize(text, mapping)
        assert "756.1234.5678.90" not in result.text
        assert result.replacements >= 1

    def test_uid_detected(self, engine, mapping):
        text = "Die Gesellschaft CHE-109.876.543 ist im HR eingetragen."
        result = engine.anonymize(text, mapping)
        assert "CHE-109.876.543" not in result.text

    def test_iban_detected(self, engine, mapping):
        text = "Zahlung auf IBAN CH93 0076 2011 6238 5295 7"
        result = engine.anonymize(text, mapping)
        assert "CH93 0076 2011 6238 5295 7" not in result.text

    def test_email_detected(self, engine, mapping):
        text = "Kontakt: hans.mueller@bluewin.ch"
        result = engine.anonymize(text, mapping)
        assert "hans.mueller@bluewin.ch" not in result.text

    def test_phone_detected(self, engine, mapping):
        text = "Tel. +41 61 295 12 34"
        result = engine.anonymize(text, mapping)
        assert "+41 61 295 12 34" not in result.text

    def test_plz_city_detected(self, engine, mapping):
        text = "wohnhaft in 4051 Basel"
        result = engine.anonymize(text, mapping)
        assert result.detections

    def test_grundbuch_detected(self, engine, mapping):
        text = "betreffend GB Basel Nr. 4567, Parzelle 890"
        result = engine.anonymize(text, mapping)
        assert "GB Basel Nr. 4567" not in result.text

    def test_handelsregister_detected(self, engine, mapping):
        text = "eingetragen unter CH-270.3.015.456-7"
        result = engine.anonymize(text, mapping)
        assert "CH-270.3.015.456-7" not in result.text

    def test_birth_date_with_context(self, engine, mapping):
        text = "Hans Müller, geb. 12.05.1978, wohnhaft in"
        result = engine.anonymize(text, mapping)
        assert "12.05.1978" not in result.text


# ============================================================
# TESTS: LEGAL REFERENCE PRESERVATION
# ============================================================

class TestPreservation:
    """Test that legal references are NEVER anonymized."""

    def test_bge_preserved(self, engine, mapping):
        text = "Gemäss BGE 147 III 440 E. 3.1 ist"
        result = engine.anonymize(text, mapping)
        assert "BGE 147 III 440" in result.text

    def test_bger_case_number_preserved(self, engine, mapping):
        text = "siehe auch 4A_251/2023 E. 4.2"
        result = engine.anonymize(text, mapping)
        assert "4A_251/2023" in result.text

    def test_article_reference_preserved(self, engine, mapping):
        text = "Art. 97 Abs. 1 OR i.V.m. Art. 398 Abs. 2 OR"
        result = engine.anonymize(text, mapping)
        assert "Art. 97 Abs. 1 OR" in result.text
        assert "Art. 398 Abs. 2 OR" in result.text

    def test_court_name_preserved(self, engine, mapping):
        text = "An das Zivilgericht Basel-Stadt"
        result = engine.anonymize(text, mapping)
        assert "Zivilgericht Basel-Stadt" in result.text

    def test_legal_terms_preserved(self, engine, mapping):
        text = "Die Klageschrift wird eingereicht. Rechtsbegehren folgen."
        result = engine.anonymize(text, mapping)
        assert "Klageschrift" in result.text
        assert "Rechtsbegehren" in result.text

    def test_authority_preserved(self, engine, mapping):
        text = "Die FINMA hat die Bewilligung erteilt."
        result = engine.anonymize(text, mapping)
        assert "FINMA" in result.text

    def test_multiple_bge_preserved(self, engine, mapping):
        text = "BGE 140 III 86 E. 5 und BGE 147 III 440 bleiben massgebend."
        result = engine.anonymize(text, mapping)
        assert "BGE 140 III 86" in result.text
        assert "BGE 147 III 440" in result.text

    def test_party_roles_preserved(self, engine, mapping):
        text = "Der Kläger beantragt, die Beklagte sei zu verpflichten."
        result = engine.anonymize(text, mapping)
        assert "Kläger" in result.text
        assert "Beklagte" in result.text

    def test_bundesgericht_preserved(self, engine, mapping):
        text = "Das Bundesgericht hat in ständiger Rechtsprechung entschieden"
        result = engine.anonymize(text, mapping)
        assert "Bundesgericht" in result.text


# ============================================================
# TESTS: MAPPING CONSISTENCY
# ============================================================

class TestMappingConsistency:
    """Test that the same entity always gets the same placeholder."""

    def test_same_entity_same_placeholder(self, engine, mapping):
        text = "Die CHE-109.876.543 ist bekannt. Die CHE-109.876.543 bestätigt."
        result = engine.anonymize(text, mapping)
        for entry in mapping.entries.values():
            if entry.original == "CHE-109.876.543":
                assert result.text.count(entry.placeholder) == 2

    def test_different_entities_different_placeholders(self, engine, mapping):
        text = ("IBAN CH93 0076 2011 6238 5295 7 und "
                "IBAN CH44 0076 2011 6238 5295 8")
        result = engine.anonymize(text, mapping)
        financial_entries = [e for e in mapping.entries.values()
                           if e.entity_type == "financial"]
        assert len(financial_entries) == 2

    def test_mapping_persists_across_documents(self, engine, mapping):
        text1 = "CHE-109.876.543 in Dokument 1"
        text2 = "CHE-109.876.543 in Dokument 2"
        result1 = engine.anonymize(text1, mapping)
        result2 = engine.anonymize(text2, mapping)
        for entry in mapping.entries.values():
            if entry.original == "CHE-109.876.543":
                assert entry.placeholder in result1.text
                assert entry.placeholder in result2.text

    def test_manual_mapping_respected(self, engine, mapping):
        mapping.add_manual("Hans Müller", "Partei A", "person")
        assert mapping.get_original("Partei A") == "Hans Müller"


# ============================================================
# TESTS: DE-ANONYMIZATION
# ============================================================

class TestDeanonymization:
    """Test that de-anonymization correctly reverses the process."""

    def test_full_roundtrip(self, engine, mapping):
        original = "Die CHE-109.876.543 schuldet CHF 100'000.--"
        result = engine.anonymize(original, mapping)
        restored = deanonymize(result.text, mapping)
        assert "CHE-109.876.543" in restored

    def test_manual_mapping_roundtrip(self, engine, mapping):
        mapping.add_manual("Brunner AG", "Gesellschaft A", "company")
        anonymized = "Brunner AG lieferte nicht.".replace("Brunner AG", "Gesellschaft A")
        restored = deanonymize(anonymized, mapping)
        assert "Brunner AG" in restored

    def test_multiple_entities_roundtrip(self, engine, mapping):
        text = ("AHV-Nr. 756.1234.5678.90 gehört zum Inhaber von "
                "IBAN CH93 0076 2011 6238 5295 7")
        result = engine.anonymize(text, mapping)
        restored = deanonymize(result.text, mapping)
        assert "756.1234.5678.90" in restored
        assert "CH93 0076 2011 6238 5295 7" in restored


# ============================================================
# TESTS: MAPPING TABLE
# ============================================================

class TestMappingTable:
    """Test mapping table operations."""

    def test_create_and_save(self, tmp_path):
        mt = MappingTable(matter_id="M-2026-001")
        mt.get_or_create("Hans Müller", "person", "ner")
        mt.get_or_create("Brunner AG", "company", "ner")
        path = tmp_path / "mapping.json"
        mt.save(str(path))
        assert path.exists()

    def test_load_roundtrip(self, tmp_path):
        mt = MappingTable(matter_id="M-2026-001")
        p1 = mt.get_or_create("Hans Müller", "person")
        p2 = mt.get_or_create("Brunner AG", "company")
        path = tmp_path / "mapping.json"
        mt.save(str(path))
        mt2 = MappingTable.load(str(path))
        assert mt2.matter_id == "M-2026-001"
        assert len(mt2.entries) == 2
        assert mt2.get_original(p1) == "Hans Müller"
        assert mt2.get_original(p2) == "Brunner AG"

    def test_alpha_labels(self):
        mt = MappingTable()
        labels = []
        for i in range(30):
            label = mt.get_or_create(f"Person {i}", "person")
            labels.append(label)
        assert labels[0] == "Person A"
        assert labels[25] == "Person Z"
        assert labels[26] == "Person AA"

    def test_stats(self):
        mt = MappingTable()
        mt.get_or_create("Hans", "person")
        mt.get_or_create("Fritz", "person")
        mt.get_or_create("AG", "company")
        assert mt.stats == {"person": 2, "company": 1}


# ============================================================
# TESTS: REALISTIC DOCUMENTS
# ============================================================

class TestRealisticDocuments:
    """Test against full-length realistic Swiss legal documents."""

    def test_klageschrift_anonymization(self, engine, mapping):
        result = engine.anonymize(SAMPLE_KLAGESCHRIFT, mapping)
        assert "756.1234.5678.90" not in result.text
        assert "CHE-109.876.543" not in result.text
        assert "CH93 0076 2011" not in result.text
        assert "hans.mueller@bluewin.ch" not in result.text
        assert "+41 61 295 12 34" not in result.text
        assert "BGE 147 III 440" in result.text
        assert "4A_251/2023" in result.text
        assert "Art. 97 Abs. 1 OR" in result.text
        assert "Art. 398 Abs. 2 OR" in result.text
        assert "BGE 140 III 86" in result.text
        assert "KLAGESCHRIFT" in result.text
        assert "Zivilgericht Basel-Stadt" in result.text
        assert "RECHTSBEGEHREN" in result.text
        assert "SACHVERHALT" in result.text
        assert result.replacements >= 5

    def test_vertrag_anonymization(self, engine, mapping):
        result = engine.anonymize(SAMPLE_VERTRAG, mapping)
        assert "CHE-234.567.891" not in result.text
        assert "CHE-345.678.912" not in result.text
        assert "CH-270.3.015.456-7" not in result.text
        assert "AKTIONÄRBINDUNGSVERTRAG" in result.text

    def test_klageschrift_deanonymization(self, engine, mapping):
        result = engine.anonymize(SAMPLE_KLAGESCHRIFT, mapping)
        restored = deanonymize(result.text, mapping)
        assert "756.1234.5678.90" in restored
        assert "CHE-109.876.543" in restored
        assert "hans.mueller@bluewin.ch" in restored

    def test_verification_on_good_output(self, engine, mapping):
        result = engine.anonymize(SAMPLE_KLAGESCHRIFT, mapping)
        leaks = engine.verify(result.text, mapping)
        exact_leaks = [l for l in leaks if l.startswith("LEAK:")]
        assert len(exact_leaks) == 0, f"Exact leaks found: {exact_leaks}"


# ============================================================
# TESTS: EDGE CASES
# ============================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_empty_text(self, engine, mapping):
        result = engine.anonymize("", mapping)
        assert result.text == ""
        assert result.replacements == 0

    def test_no_sensitive_data(self, engine, mapping):
        text = "Gemäss Art. 97 OR haftet der Schuldner."
        result = engine.anonymize(text, mapping)
        assert "Art. 97 OR" in result.text

    def test_only_legal_references(self, engine, mapping):
        text = "BGE 147 III 440, 4A_251/2023, Art. 97 Abs. 1 OR"
        result = engine.anonymize(text, mapping)
        assert result.text == text

    def test_unicode_handling(self, engine, mapping):
        text = "Frau Müller-Lüönd, geb. 03.07.1965, wohnhaft Hönggerstrasse"
        result = engine.anonymize(text, mapping)
        assert result is not None

    def test_multiple_ahv_numbers(self, engine, mapping):
        text = ("Versicherter 756.1111.2222.33 und "
                "Mitversicherte 756.4444.5555.66")
        result = engine.anonymize(text, mapping)
        assert "756.1111.2222.33" not in result.text
        assert "756.4444.5555.66" not in result.text
        assert len([e for e in mapping.entries.values()
                    if e.entity_type == "identifier"]) == 2

    def test_whitespace_only(self, engine, mapping):
        result = engine.anonymize("   \n\n\t  ", mapping)
        assert result.replacements == 0

    def test_legal_url_preserved(self, engine, mapping):
        text = "Siehe https://www.bger.ch/ext/eurospider/live/de/php/aza/..."
        result = engine.anonymize(text, mapping)
        assert "bger.ch" in result.text

    def test_non_legal_url_anonymized(self, engine, mapping):
        text = "Website: https://www.mueller-anwalt.ch/team"
        result = engine.anonymize(text, mapping)
        assert "mueller-anwalt.ch" not in result.text


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
