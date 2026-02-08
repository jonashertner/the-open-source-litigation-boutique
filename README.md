# The Open Source Litigation Boutique

Open-source tools for litigation professionals. Built by a practicing Swiss lawyer.

## What's Here

### 🔒 [Anonymizer](./anonymizer/)

Swiss-law-compliant document anonymization. Strips personal identifiers (AHV numbers, UIDs, IBANs, Handelsregister numbers, addresses, phone numbers, emails, birth dates) while preserving legal references (BGE citations, BGer case numbers, article references, court names, legal terms of art).

**Supports**: TXT, Markdown (PDF/DOCX text extraction coming)
**Patterns**: Swiss-specific (extensible to other jurisdictions)
**Interface**: CLI
**41 tests passing**

```bash
cd anonymizer

# Anonymize a document
python anonymize.py input.txt -o anonymized.txt -m mapping.json --matter M-2026-001

# Pre-define party names
python anonymize.py brief.txt -o anon.txt -m mapping.json \
    --define "Hans Müller=Kläger" \
    --define "Brunner AG=Beklagte"

# Verify no leaks
python anonymize.py --verify anonymized.txt -m mapping.json

# Restore real names in AI-generated draft
python anonymize.py --reverse draft.txt -m mapping.json -o final.txt

# Inspect mapping table
python anonymize.py --inspect -m mapping.json
```

### 📋 Prompts *(coming next)*

A library of prompts that produce world-class legal analysis when used with Claude or any LLM. Each prompt encodes the methodology of an experienced Swiss litigator for a specific task. Designed to work in any chat interface — no special tools required.

Planned (in priority order):
1. **Case Assessment & Intake** — analyze facts, identify gaps, assess risk
2. **Legal Research** — systematic research with Swiss legal data sources
3. **Adversarial Review** — write opposing counsel's best argument
4. **Strategy & Settlement** — evaluate litigation paths, costs, probabilities
5. **Drafting** — Klageschriften, Berufungen, Gutachten with ZPO compliance

### ⚡ Skills *(coming after prompts)*

Claude Code / Cowork skill package that wraps the prompts with auto-triggering, MCP connections to Swiss legal databases (entscheidsuche.ch for case law, fedlex.admin.ch for legislation), and slash commands.

## Data Sources

The tools and prompts are designed to work with:

| Source | Content | Access |
|--------|---------|--------|
| [fedlex.admin.ch](https://www.fedlex.admin.ch) | All federal legislation (SR/RS) | SPARQL endpoint, open data |
| [entscheidsuche.ch](https://entscheidsuche.ch) | 844K+ Swiss court decisions | Elasticsearch API, free |
| [voilaj/swiss-caselaw](https://huggingface.co/datasets/voilaj/swiss-caselaw) | 844K decisions dataset | HuggingFace, free download |
| [bger.ch](https://www.bger.ch) | Federal Supreme Court decisions | Web |

## Philosophy

**The lawyer stays sovereign.** These tools assist — they don't decide. Every output must be reviewed by a licensed attorney before being relied upon.

**Security by architecture.** The anonymizer ensures sensitive data never reaches external services. The mapping table (the only artifact linking placeholders to real identities) supports AES-256 encryption and should be deleted when no longer needed.

**Open source, open methodology.** Every prompt, every pattern, every skill is visible and auditable. Fork it, adapt it to your jurisdiction, contribute improvements.

## License

Apache 2.0. See [LICENSE](./LICENSE).

## Contributing

Contributions welcome. Especially:
- Additional jurisdiction patterns (Germany, Austria, France, etc.)
- Prompt refinements based on real-world use
- Additional document templates
- Bug reports from production use

## Disclaimer

This software assists with legal workflows but does not provide legal advice. All outputs must be reviewed by qualified legal professionals. AI-generated analysis should never be relied upon without verification by a licensed attorney.
