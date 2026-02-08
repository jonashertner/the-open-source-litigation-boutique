"""
Mapping Table
=============
Manages entity→placeholder mappings for a legal matter.
The mapping is the ONLY artifact linking anonymized text to real identities.

Store encrypted in production. Delete when no longer needed.
Subject to BGFA Art. 13 professional secrecy.
"""

import json
import hashlib
import base64
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Optional, Dict, Any
from pathlib import Path

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    _HAS_CRYPTO = True
except ImportError:
    _HAS_CRYPTO = False


# Placeholder templates per entity type
LABEL_TEMPLATES = {
    "person":     lambda n: f"Person {_alpha(n)}",
    "company":    lambda n: f"Gesellschaft {_alpha(n)}",
    "financial":  lambda n: f"[KONTO-{n:03d}]",
    "address":    lambda n: f"Adresse {n}",
    "property":   lambda n: f"Liegenschaft {n}",
    "identifier": lambda n: f"[ID-{n:03d}]",
    "date":       lambda n: f"[DATUM-{n:03d}]",
    "other":      lambda n: f"[REDACTED-{n:03d}]",
}


def _alpha(n: int) -> str:
    """1→A, 2→B, ..., 26→Z, 27→AA."""
    result = ""
    while n > 0:
        n -= 1
        result = chr(65 + (n % 26)) + result
        n //= 26
    return result


@dataclass
class MappingEntry:
    """A single entity mapping."""
    original: str
    placeholder: str
    entity_type: str
    source_pattern: str
    first_seen: str
    occurrences: int


class MappingTable:
    """
    Manages entity-to-placeholder mappings for a legal matter.
    Thread-safe for single-process use.
    """

    def __init__(self, matter_id: str = "UNASSIGNED"):
        self.matter_id = matter_id
        self.created_at = datetime.now(timezone.utc).isoformat()
        self._entries: Dict[str, MappingEntry] = {}
        self._counters: Dict[str, int] = {t: 0 for t in LABEL_TEMPLATES}
        self._reverse: Dict[str, str] = {}  # placeholder → original

    def get_or_create(
        self, entity: str, entity_type: str, source_pattern: str = "manual",
    ) -> str:
        """Get existing placeholder or create a new one."""
        key = self._make_key(entity, entity_type)

        if key in self._entries:
            self._entries[key].occurrences += 1
            return self._entries[key].placeholder

        if entity_type not in self._counters:
            entity_type = "other"

        self._counters[entity_type] += 1
        n = self._counters[entity_type]
        label_fn = LABEL_TEMPLATES.get(entity_type, LABEL_TEMPLATES["other"])
        placeholder = label_fn(n)

        entry = MappingEntry(
            original=entity,
            placeholder=placeholder,
            entity_type=entity_type,
            source_pattern=source_pattern,
            first_seen=datetime.now(timezone.utc).isoformat(),
            occurrences=1,
        )

        self._entries[key] = entry
        self._reverse[placeholder] = entity
        return placeholder

    def get_placeholder(self, entity: str, entity_type: str) -> Optional[str]:
        key = self._make_key(entity, entity_type)
        entry = self._entries.get(key)
        return entry.placeholder if entry else None

    def get_original(self, placeholder: str) -> Optional[str]:
        return self._reverse.get(placeholder)

    def add_manual(self, original: str, placeholder: str, entity_type: str):
        """Manually define a mapping (for party designations, etc.)."""
        key = self._make_key(original, entity_type)
        entry = MappingEntry(
            original=original,
            placeholder=placeholder,
            entity_type=entity_type,
            source_pattern="manual",
            first_seen=datetime.now(timezone.utc).isoformat(),
            occurrences=0,
        )
        self._entries[key] = entry
        self._reverse[placeholder] = original

    @property
    def entries(self) -> Dict[str, MappingEntry]:
        return dict(self._entries)

    @property
    def stats(self) -> Dict[str, int]:
        s: Dict[str, int] = {}
        for e in self._entries.values():
            s[e.entity_type] = s.get(e.entity_type, 0) + 1
        return s

    # ---- Serialization ----

    def to_dict(self) -> Dict[str, Any]:
        return {
            "anonymizer_version": "0.2.0",
            "matter_id": self.matter_id,
            "created_at": self.created_at,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "counters": self._counters,
            "entry_count": len(self._entries),
            "entries": {
                key: {
                    "original": e.original,
                    "placeholder": e.placeholder,
                    "entity_type": e.entity_type,
                    "source_pattern": e.source_pattern,
                    "first_seen": e.first_seen,
                    "occurrences": e.occurrences,
                }
                for key, e in self._entries.items()
            },
            "_WARNING": (
                "This file maps anonymized placeholders to real identities. "
                "Subject to BGFA Art. 13 professional secrecy. "
                "Store encrypted. Delete when no longer needed."
            ),
        }

    def save(self, path: str):
        """Save as plaintext JSON. Development only."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    def save_encrypted(self, path: str, password: str):
        """Save encrypted with AES-256 (Fernet)."""
        if not _HAS_CRYPTO:
            raise ImportError(
                "Encryption requires 'cryptography'. Install: pip install cryptography"
            )
        fernet = self._derive_fernet(password)
        plaintext = json.dumps(self.to_dict(), ensure_ascii=False).encode("utf-8")
        with open(path, "wb") as f:
            f.write(fernet.encrypt(plaintext))

    @classmethod
    def load(cls, path: str) -> "MappingTable":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls._from_dict(data)

    @classmethod
    def load_encrypted(cls, path: str, password: str) -> "MappingTable":
        if not _HAS_CRYPTO:
            raise ImportError("Decryption requires 'cryptography'.")
        with open(path, "rb") as f:
            encrypted = f.read()
        fernet = cls._derive_fernet(password)
        data = json.loads(fernet.decrypt(encrypted).decode("utf-8"))
        return cls._from_dict(data)

    @classmethod
    def _from_dict(cls, data: Dict) -> "MappingTable":
        mt = cls(matter_id=data.get("matter_id", data.get("matter_code", "LOADED")))
        mt.created_at = data.get("created_at", mt.created_at)
        mt._counters = data.get("counters", mt._counters)
        for key, ed in data.get("entries", {}).items():
            entry = MappingEntry(
                original=ed["original"],
                placeholder=ed["placeholder"],
                entity_type=ed["entity_type"],
                source_pattern=ed.get("source_pattern", "unknown"),
                first_seen=ed.get("first_seen", ""),
                occurrences=ed.get("occurrences", 0),
            )
            mt._entries[key] = entry
            mt._reverse[entry.placeholder] = entry.original
        return mt

    @staticmethod
    def _make_key(entity: str, entity_type: str) -> str:
        normalized = " ".join(entity.strip().split()).lower()
        return f"{entity_type}:{normalized}"

    @staticmethod
    def _derive_fernet(password: str) -> "Fernet":
        salt = hashlib.sha256(b"litigation-anonymizer-salt-v1").digest()[:16]
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(), length=32,
            salt=salt, iterations=480000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return Fernet(key)

    def summary(self) -> str:
        lines = [
            f"Mapping Table: {self.matter_id}",
            f"Created: {self.created_at}",
            f"Total entities: {len(self._entries)}",
            "",
            "By type:",
        ]
        for etype, count in sorted(self.stats.items()):
            lines.append(f"  {etype}: {count}")
        lines.append("")
        lines.append("Mappings:")
        for entry in sorted(self._entries.values(), key=lambda e: e.placeholder):
            lines.append(
                f"  {entry.placeholder:25s} ← {entry.original} "
                f"[{entry.entity_type}, {entry.occurrences}x]"
            )
        return "\n".join(lines)

    def __repr__(self):
        return (
            f"MappingTable(matter='{self.matter_id}', "
            f"entries={len(self._entries)}, stats={self.stats})"
        )
