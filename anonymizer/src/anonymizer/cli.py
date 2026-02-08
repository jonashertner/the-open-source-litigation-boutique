#!/usr/bin/env python3
"""
Litigation Anonymizer — CLI
============================
Swiss-law-compliant document anonymization.

Usage:
    anonymize run input.pdf -o output.txt -m mapping.json --matter M-2026-001
    anonymize run ./docs/ -o ./anon/ -m mapping.json
    anonymize verify output.txt -m mapping.json
    anonymize restore draft.txt -m mapping.json -o final.txt
    anonymize inspect -m mapping.json
    anonymize init --matter M-2026-001 --define "Hans Müller=Kläger"
"""

import argparse
import sys
from pathlib import Path

from anonymizer.engine import AnonymizationEngine, AnonymizationResult
from anonymizer.mapping import MappingTable
from anonymizer.extract import extract_text


def cmd_run(args):
    """Anonymize a file or directory."""
    input_path = Path(args.input)

    # Load or create mapping
    if args.mapping and Path(args.mapping).exists():
        mt = MappingTable.load(args.mapping)
        print(f"Loaded mapping: {args.mapping} ({len(mt.entries)} entries)")
    else:
        mt = MappingTable(matter_id=args.matter or "UNASSIGNED")
        print(f"New mapping for matter: {mt.matter_id}")

    # Manual definitions
    if args.define:
        for d in args.define:
            if "=" not in d:
                print(f"  SKIP invalid definition: {d}", file=sys.stderr)
                continue
            original, placeholder = d.split("=", 1)
            etype = _infer_type(placeholder)
            mt.add_manual(original.strip(), placeholder.strip(), etype)
            print(f"  Manual: {original.strip()} → {placeholder.strip()}")

    engine = AnonymizationEngine(
        jurisdiction=args.jurisdiction,
        use_ner=not args.no_ner,
    )

    if input_path.is_file():
        _run_single(engine, input_path, args.output, mt, args)
    elif input_path.is_dir():
        _run_directory(engine, input_path, args.output, mt, args)
    else:
        print(f"ERROR: '{input_path}' not found", file=sys.stderr)
        sys.exit(1)

    # Save mapping
    mapping_path = args.mapping or "mapping.json"
    mt.save(mapping_path)
    print(f"\nMapping saved: {mapping_path} ({len(mt.entries)} entities)")
    print(f"⚠  Mapping contains identifiable data — store securely (BGFA Art. 13)")


def _run_single(engine, input_path, output_path, mt, args):
    """Anonymize one file."""
    # Extract text
    try:
        text = extract_text(str(input_path))
    except (ValueError, ImportError, RuntimeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

    result = engine.anonymize(text, mt)

    # Write output
    out = Path(output_path) if output_path else input_path.with_suffix(".anon.txt")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(result.text, encoding="utf-8")

    _print_result(input_path, out, result)

    if args.auto_verify:
        leaks = engine.verify(result.text, mt)
        if leaks:
            print(f"\n⚠  VERIFICATION WARNINGS:")
            for leak in leaks:
                print(f"  {leak}")
        else:
            print(f"✓ Verification passed")


def _run_directory(engine, input_dir, output_dir, mt, args):
    """Anonymize all supported files in a directory."""
    out_dir = Path(output_dir) if output_dir else Path(str(input_dir) + "_anonymized")
    out_dir.mkdir(parents=True, exist_ok=True)

    supported = {".txt", ".md", ".text", ".pdf", ".docx"}
    files = sorted(f for f in input_dir.rglob("*") if f.suffix.lower() in supported)

    if not files:
        print(f"No supported files in {input_dir}")
        print(f"Supported: {', '.join(sorted(supported))}")
        return

    print(f"Found {len(files)} files\n")
    total = 0

    for fp in files:
        relative = fp.relative_to(input_dir)
        out_file = out_dir / relative.with_suffix(".anon.txt")
        out_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            text = extract_text(str(fp))
        except Exception as e:
            print(f"  ✗ {fp.name}: {e}")
            continue

        result = engine.anonymize(text, mt)
        out_file.write_text(result.text, encoding="utf-8")
        total += result.replacements

        status = "✓" if not result.warnings else "⚠"
        print(f"  {status} {fp.name}: {result.replacements} replacements")

    print(f"\nTotal: {len(files)} files, {total} replacements")


def cmd_verify(args):
    """Verify anonymized text for leaked entities."""
    mt = MappingTable.load(args.mapping)
    text = Path(args.input).read_text(encoding="utf-8")

    engine = AnonymizationEngine(jurisdiction=args.jurisdiction)
    leaks = engine.verify(text, mt)

    if leaks:
        print(f"⚠  {len(leaks)} potential leaks:\n")
        for leak in leaks:
            print(f"  {leak}")
        sys.exit(1)
    else:
        print(f"✓ No leaks detected ({len(mt.entries)} entities checked)")


def cmd_restore(args):
    """De-anonymize a file (reverse placeholders)."""
    mt = MappingTable.load(args.mapping)
    text = Path(args.input).read_text(encoding="utf-8")

    # Replace longest placeholders first
    entries = sorted(mt.entries.values(), key=lambda e: len(e.placeholder), reverse=True)
    result = text
    for entry in entries:
        result = result.replace(entry.placeholder, entry.original)

    out = Path(args.output) if args.output else Path(args.input).with_suffix(".restored.txt")
    out.write_text(result, encoding="utf-8")

    print(f"Restored: {args.input} → {out}")
    print(f"⚠  Output contains identifiable data")


def cmd_inspect(args):
    """Show mapping table contents."""
    mt = MappingTable.load(args.mapping)
    print(mt.summary())


def cmd_init(args):
    """Create a new mapping table."""
    mt = MappingTable(matter_id=args.matter)

    if args.define:
        for d in args.define:
            if "=" not in d:
                continue
            original, placeholder = d.split("=", 1)
            etype = _infer_type(placeholder)
            mt.add_manual(original.strip(), placeholder.strip(), etype)
            print(f"  {placeholder.strip():25s} ← {original.strip()} [{etype}]")

    path = args.mapping or f"mapping-{args.matter}.json"
    mt.save(path)
    print(f"\nMapping created: {path}")
    print(f"  Matter: {args.matter}, entries: {len(mt.entries)}")


def _infer_type(placeholder: str) -> str:
    p = placeholder.lower().strip()
    if any(x in p for x in ["person", "partei", "kläger", "beklagt",
                             "demandeur", "défendeur", "attore", "convenuto"]):
        return "person"
    elif any(x in p for x in ["gesellschaft", "firma", "ag", "gmbh", "sa", "sàrl"]):
        return "company"
    elif any(x in p for x in ["bank", "konto", "compte"]):
        return "financial"
    elif any(x in p for x in ["adresse", "strasse", "weg", "rue", "via"]):
        return "address"
    elif any(x in p for x in ["liegenschaft", "grundstück", "parzelle", "immeuble"]):
        return "property"
    return "other"


def _print_result(input_path, output_path, result: AnonymizationResult):
    print(f"\nAnonymized:")
    print(f"  Input:        {input_path}")
    print(f"  Output:       {output_path}")
    print(f"  Replacements: {result.replacements}")
    print(f"  Preserved:    {result.preserved} legal references")
    print(f"  Detections:   {len(result.detections)} entities")
    if result.warnings:
        for w in result.warnings:
            print(f"  ⚠  {w}")


def main():
    parser = argparse.ArgumentParser(
        prog="anonymize",
        description="Litigation Anonymizer — Swiss-law-compliant document anonymization",
    )
    sub = parser.add_subparsers(dest="command", help="Command")

    # -- run --
    p_run = sub.add_parser("run", help="Anonymize a file or directory")
    p_run.add_argument("input", help="Input file (.pdf, .docx, .txt, .md) or directory")
    p_run.add_argument("-o", "--output", help="Output file or directory")
    p_run.add_argument("-m", "--mapping", help="Mapping table path (JSON)")
    p_run.add_argument("--matter", default="UNASSIGNED", help="Matter ID")
    p_run.add_argument("--define", action="append",
                       help="Pre-define mapping: 'Original=Placeholder' (repeatable)")
    p_run.add_argument("--jurisdiction", default="ch", help="Pattern jurisdiction")
    p_run.add_argument("--no-ner", action="store_true", help="Disable NER")
    p_run.add_argument("--auto-verify", action="store_true",
                       help="Verify after anonymization")

    # -- verify --
    p_ver = sub.add_parser("verify", help="Check anonymized file for leaked entities")
    p_ver.add_argument("input", help="Anonymized file to check")
    p_ver.add_argument("-m", "--mapping", required=True, help="Mapping table")
    p_ver.add_argument("--jurisdiction", default="ch")

    # -- restore --
    p_res = sub.add_parser("restore", help="De-anonymize (restore real names)")
    p_res.add_argument("input", help="Anonymized file")
    p_res.add_argument("-m", "--mapping", required=True, help="Mapping table")
    p_res.add_argument("-o", "--output", help="Output file")

    # -- inspect --
    p_ins = sub.add_parser("inspect", help="Show mapping table contents")
    p_ins.add_argument("-m", "--mapping", required=True, help="Mapping table")

    # -- init --
    p_ini = sub.add_parser("init", help="Create new mapping table")
    p_ini.add_argument("--matter", required=True, help="Matter ID")
    p_ini.add_argument("-m", "--mapping", help="Output path")
    p_ini.add_argument("--define", action="append",
                       help="Pre-define mapping: 'Original=Placeholder'")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    {"run": cmd_run, "verify": cmd_verify, "restore": cmd_restore,
     "inspect": cmd_inspect, "init": cmd_init}[args.command](args)


if __name__ == "__main__":
    main()
