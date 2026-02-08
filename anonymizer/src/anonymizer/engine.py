"""
Anonymization Engine
====================
Core 4-phase pipeline:
  1. PROTECT — shield legal references from replacement
  2. DETECT  — find personal/entity data via patterns + optional NER
  3. FILTER  — remove detections that overlap protected spans
  4. REPLACE — substitute with consistent placeholders

Design principle: fail safe — when in doubt, anonymize.
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict

from anonymizer.mapping import MappingTable
from anonymizer.patterns import (
    get_patterns, DetectPattern, PreservePattern,
    KNOWN_PLACES, LEGAL_TERMS_NER_FILTER,
)

# Optional NER
try:
    import spacy
    _HAS_SPACY = True
except ImportError:
    _HAS_SPACY = False


@dataclass
class Detection:
    """A detected entity in text."""
    start: int
    end: int
    original: str
    entity_type: str
    source: str         # pattern name or "ner"
    confidence: float   # 0.0–1.0


@dataclass
class AnonymizationResult:
    """Result of anonymizing a document."""
    text: str
    original_length: int
    detections: List[Detection]
    replacements: int
    preserved: int
    warnings: List[str]

    @property
    def detection_rate(self) -> float:
        total_chars = sum(d.end - d.start for d in self.detections)
        return total_chars / self.original_length if self.original_length > 0 else 0.0


class AnonymizationEngine:
    """
    Core engine. Pattern-based detection always runs. NER (spaCy)
    is optional and adds name/organization detection.

    Usage:
        engine = AnonymizationEngine()
        mapping = MappingTable(matter_id="M-2026-001")
        result = engine.anonymize(text, mapping)
    """

    def __init__(
        self,
        jurisdiction: str = "ch",
        use_ner: bool = True,
        ner_model: str = "de_core_news_lg",
    ):
        self.jurisdiction = jurisdiction
        self.detect_patterns, self.preserve_patterns = get_patterns(jurisdiction)
        self.nlp = None

        if use_ner and _HAS_SPACY:
            try:
                self.nlp = spacy.load(ner_model)
            except OSError:
                pass  # model not installed — regex-only

    @property
    def has_ner(self) -> bool:
        return self.nlp is not None

    def anonymize(self, text: str, mapping: MappingTable) -> AnonymizationResult:
        """Anonymize text. Returns AnonymizationResult with anonymized text and metadata."""
        warnings: List[str] = []
        original_length = len(text)

        # Phase 1: PROTECT
        protected_spans = self._find_protected_spans(text)

        # Phase 2: DETECT
        detections = self._detect_patterns(text)

        if self.nlp is not None:
            ner_detections = self._detect_ner(text, protected_spans)
            detections = self._merge_detections(detections, ner_detections)
        else:
            warnings.append(
                "NER unavailable — regex-only mode. "
                "For better name/org detection: "
                "pip install spacy && python -m spacy download de_core_news_lg"
            )

        # Phase 3: FILTER
        filtered = [
            d for d in detections
            if not self._overlaps_protected(d.start, d.end, protected_spans)
        ]

        # Phase 4: REPLACE (reverse order to preserve positions)
        sorted_dets = sorted(filtered, key=lambda d: d.start, reverse=True)
        anonymized = text
        replacement_count = 0

        for det in sorted_dets:
            placeholder = mapping.get_or_create(
                det.original, det.entity_type, det.source,
            )
            anonymized = anonymized[:det.start] + placeholder + anonymized[det.end:]
            replacement_count += 1

        # Phase 4b: apply manual mappings not caught by detection
        for entry in mapping.entries.values():
            if entry.source_pattern == "manual" and entry.original in anonymized:
                count = anonymized.count(entry.original)
                anonymized = anonymized.replace(entry.original, entry.placeholder)
                replacement_count += count

        return AnonymizationResult(
            text=anonymized,
            original_length=original_length,
            detections=filtered,
            replacements=replacement_count,
            preserved=len(protected_spans),
            warnings=warnings,
        )

    def verify(self, anonymized_text: str, mapping: MappingTable) -> List[str]:
        """
        Check anonymized text for leaked entities.
        Returns list of warnings (empty = passed).
        """
        leaks: List[str] = []
        for entry in mapping.entries.values():
            if entry.original in anonymized_text:
                leaks.append(
                    f"LEAK: '{entry.original}' ({entry.entity_type}) "
                    f"still present"
                )
            if entry.entity_type in ("person", "company"):
                for part in entry.original.split():
                    if len(part) > 3 and part.lower() in anonymized_text.lower():
                        if part.lower() not in entry.placeholder.lower():
                            leaks.append(
                                f"POSSIBLE LEAK: '{part}' (part of "
                                f"'{entry.original}') may be present"
                            )
        return leaks

    # ---- Phase 1: Protection ----

    def _find_protected_spans(self, text: str) -> List[Tuple[int, int]]:
        spans = []
        for pat in self.preserve_patterns:
            for m in pat.regex.finditer(text):
                spans.append((m.start(), m.end()))
        return self._merge_spans(spans)

    # ---- Phase 2a: Pattern detection ----

    def _detect_patterns(self, text: str) -> List[Detection]:
        dets = []
        for pat in self.detect_patterns:
            for m in pat.regex.finditer(text):
                dets.append(Detection(
                    start=m.start(), end=m.end(),
                    original=m.group(),
                    entity_type=pat.entity_type,
                    source=pat.name,
                    confidence=0.9,
                ))
        return dets

    # ---- Phase 2b: NER detection ----

    def _detect_ner(self, text: str, protected: List[Tuple[int, int]]) -> List[Detection]:
        if self.nlp is None:
            return []

        doc = self.nlp(text)
        dets = []

        for ent in doc.ents:
            if self._overlaps_protected(ent.start_char, ent.end_char, protected):
                continue

            if ent.label_ == "PER":
                entity_type = "person"
            elif ent.label_ == "ORG":
                entity_type = "company"
            elif ent.label_ in ("LOC", "GPE"):
                if len(ent.text) < 4 or ent.text.strip() in KNOWN_PLACES:
                    continue
                entity_type = "address"
            else:
                continue

            if len(ent.text.strip()) < 2:
                continue
            if ent.text.strip() in LEGAL_TERMS_NER_FILTER:
                continue

            dets.append(Detection(
                start=ent.start_char, end=ent.end_char,
                original=ent.text,
                entity_type=entity_type,
                source="ner",
                confidence=0.7,
            ))

        return dets

    # ---- Phase 2c: Merge ----

    def _merge_detections(
        self, pattern_dets: List[Detection], ner_dets: List[Detection],
    ) -> List[Detection]:
        merged = list(pattern_dets)
        for nd in ner_dets:
            if not any(
                self._spans_overlap((nd.start, nd.end), (pd.start, pd.end))
                for pd in pattern_dets
            ):
                merged.append(nd)
        return merged

    # ---- Helpers ----

    @staticmethod
    def _merge_spans(spans: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
        if not spans:
            return []
        sorted_spans = sorted(spans)
        merged = [sorted_spans[0]]
        for s, e in sorted_spans[1:]:
            ps, pe = merged[-1]
            if s <= pe:
                merged[-1] = (ps, max(pe, e))
            else:
                merged.append((s, e))
        return merged

    @staticmethod
    def _overlaps_protected(start: int, end: int, protected: List[Tuple[int, int]]) -> bool:
        for ps, pe in protected:
            if start < pe and ps < end:
                return True
        return False

    @staticmethod
    def _spans_overlap(a: Tuple[int, int], b: Tuple[int, int]) -> bool:
        return a[0] < b[1] and b[0] < a[1]
