"""
Text Extraction
===============
Extracts plain text from PDF, DOCX, TXT, and Markdown files.
PDF via PyMuPDF (fitz). DOCX via python-docx or pandoc fallback.

Usage:
    from anonymizer.extract import extract_text
    text = extract_text("contract.pdf")
"""

import subprocess
from pathlib import Path
from typing import Optional


def extract_text(path: str, *, language: Optional[str] = None) -> str:
    """
    Extract plain text from a file.

    Supports: .pdf, .docx, .doc, .txt, .md, .text, .rtf
    Raises ValueError for unsupported types.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")

    suffix = p.suffix.lower()

    if suffix == ".pdf":
        return _extract_pdf(p)
    elif suffix == ".docx":
        return _extract_docx(p)
    elif suffix == ".doc":
        return _extract_doc(p)
    elif suffix == ".rtf":
        return _extract_rtf(p)
    elif suffix in (".txt", ".md", ".text", ".markdown"):
        return p.read_text(encoding="utf-8")
    else:
        raise ValueError(
            f"Unsupported file type: {suffix}. "
            f"Supported: .pdf, .docx, .doc, .txt, .md, .rtf"
        )


def _extract_pdf(path: Path) -> str:
    """Extract text from PDF using PyMuPDF."""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ImportError(
            "PDF extraction requires PyMuPDF. Install: pip install pymupdf"
        )

    doc = fitz.open(str(path))
    pages = []
    for page_num, page in enumerate(doc):
        text = page.get_text("text")
        if text.strip():
            pages.append(text)

    doc.close()

    if not pages:
        # Fallback: try OCR hint
        raise ValueError(
            f"No extractable text found in {path.name}. "
            f"The PDF may be scanned/image-based. "
            f"Use OCR first (e.g., ocrmypdf {path.name} output.pdf)"
        )

    return "\n\n".join(pages)


def _extract_docx(path: Path) -> str:
    """Extract text from DOCX. Tries python-docx first, then pandoc."""
    try:
        from docx import Document as DocxDocument
        doc = DocxDocument(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        if paragraphs:
            return "\n\n".join(paragraphs)
    except ImportError:
        pass
    except Exception:
        pass

    # Fallback: pandoc
    return _pandoc_extract(path)


def _extract_doc(path: Path) -> str:
    """Extract text from legacy .doc via antiword or LibreOffice."""
    # Try antiword first (lightweight)
    try:
        result = subprocess.run(
            ["antiword", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Fallback: pandoc
    return _pandoc_extract(path)


def _extract_rtf(path: Path) -> str:
    """Extract text from RTF via pandoc."""
    return _pandoc_extract(path)


def _pandoc_extract(path: Path) -> str:
    """Extract text using pandoc as fallback."""
    try:
        result = subprocess.run(
            ["pandoc", "--to", "plain", "--wrap=none", str(path)],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0:
            return result.stdout
        raise RuntimeError(f"pandoc failed: {result.stderr}")
    except FileNotFoundError:
        raise RuntimeError(
            f"Cannot extract text from {path.name}. "
            f"Install pandoc (https://pandoc.org) or python-docx."
        )
