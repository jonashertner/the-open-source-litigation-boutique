# The Open Source Litigation Boutique

**Open-sourcing world-class litigation thinking.**

This project captures and publishes the cognitive architecture of experienced litigators — the pattern recognition, adversarial modelling, strategic sequencing, and calibrated uncertainty that separates excellent advocacy from competent procedure-following. Swiss-focused, but the methodology is universal.

The core thesis is simple: legal knowledge is a public good that has been enclosed. The profession's competitive advantage was never knowledge — it was always judgment. Knowledge can be searched, prompted, looked up. Judgment is the ability to see which knowledge matters in this specific situation, how to sequence it, when to press and when to hold, how to read the court and the opponent.

We separate the two. The knowledge becomes a commons. The judgment must be earned.

## What This Project Does

The playbooks and prompts in this repository are not checklists. They are cognitive maps — structured representations of how a world-class litigator actually thinks. The kind of instinct that lets a litigator see the shape of a case before the evidence is complete. The adversarial modelling that builds opposing counsel's best brief before they do. The pattern recognition that distinguishes a witness who is remembering from one who is reconstructing.

Think: Boies-level deposition instincts. Quinn-level adversarial modelling. Sullivan-level appellate pattern recognition. Not as unreachable mystique, but as methodology that can be studied, forked, improved, and taught.

**This is a practicing Swiss litigator opening his methodology to the world.**

## Repository Structure

```
the-open-source-litigation-boutique/
├── prompts/                          # Cognitive maps for litigation tasks
│   ├── case-assessment.md            # How to think about a new case
│   ├── adversarial-review.md         # Write opposing counsel's best brief
│   └── README.md                     # Prompt design philosophy
├── anonymizer/                       # Swiss-law-compliant document anonymization
│   ├── src/anonymizer/               # Engine, CLI, patterns, web interface
│   ├── tests/                        # 41 tests passing
│   └── examples/                     # Sample input/output
├── skills/                           # Claude Code skill package (coming)
│   └── README.md
└── LICENSE                           # Apache 2.0
```

### What exists now

**Prompts** — The methodology layer. Each prompt encodes how an experienced litigator thinks about a specific task. Not templates that fill in blanks, but structured thinking processes that guide you through the analysis the way a senior partner would if they were sitting next to you. Works with any LLM.

- [Case Assessment](./prompts/case-assessment.md) — Pattern recognition, gap analysis, adversarial modelling, strategic sequencing
- [Adversarial Review](./prompts/adversarial-review.md) — Write opposing counsel's strongest brief against your own position

**Anonymizer** — Swiss-law-compliant document anonymization. Strips personal identifiers (AHV numbers, UIDs, IBANs, Handelsregister numbers, addresses, phone numbers, emails, birth dates) while preserving legal references (BGE citations, BGer case numbers, article references, court names, legal terms of art). This is infrastructure — it enables everything else by ensuring sensitive data never reaches external services.

```bash
cd anonymizer
python anonymize.py input.txt -o anonymized.txt -m mapping.json --matter M-2026-001
python anonymize.py --verify anonymized.txt -m mapping.json
python anonymize.py --reverse draft.txt -m mapping.json -o final.txt
```

### What's coming

- **Pattern library** — Recurring structures in litigation, documented in the Christopher Alexander sense. Not rules but patterns: "A witness who is too precise about dates is usually reconstructing, not remembering."
- **Annotated case journals** — Real matters (anonymized), with contemporaneous notes on what the litigator noticed, expected, got wrong, and would do differently.
- **Contract templates** — Klageschrift, Eingabe, Noveneingabe, and other standard Swiss litigation documents.
- **Claude Code skills** — Auto-triggering skill package with MCP connections to Swiss legal databases (entscheidsuche.ch, fedlex.admin.ch).
- **OpenLegalCommentary integration** — Practitioner annotations on published case law: not what the court said it decided, but what it actually decided, and what it signals for the next case.

## Data Sources

The prompts and tools are designed to work with Swiss legal data:

| Source | Content | Access |
|--------|---------|--------|
| [fedlex.admin.ch](https://www.fedlex.admin.ch) | All federal legislation (SR/RS) | SPARQL endpoint, open data |
| [entscheidsuche.ch](https://entscheidsuche.ch) | 844K+ Swiss court decisions | Elasticsearch API, free |
| [bger.ch](https://www.bger.ch) | Federal Supreme Court decisions | Web |
| [openlegalcommentary.ch](https://openlegalcommentary.ch) | Open-access legal commentary | Web, BV complete |

## Philosophy

**The knowledge belongs to no one.** Every prompt, every pattern, every cognitive map in this repository is visible, auditable, and forkable. The profession has operated on knowledge asymmetry for too long. We compete on judgment — the professional application of knowledge to specific circumstances, under professional responsibility.

**The lawyer stays sovereign.** These tools assist — they don't decide. Every output must be reviewed by a licensed attorney before being relied upon. False confidence is the most expensive product a lawyer can sell, because the client pays for it at the worst possible moment.

**Swiss-rooted, universally applicable.** The procedural context is Swiss (ZPO, BGFA, cantonal procedures). The thinking methodology works anywhere adversarial litigation exists. Fork it for your jurisdiction.

**Security by architecture.** The anonymizer ensures sensitive data never reaches external services. Professional secrecy (Art. 13 BGFA) is a non-negotiable constraint, not an afterthought.

## License

Apache 2.0. See [LICENSE](./LICENSE).

The prompts and methodology are open. Use them, adapt them, improve them. If you build something better, consider contributing it back — not because you have to, but because legal knowledge as a commons makes the whole system better.

## Contributing

Contributions welcome. Especially:
- Prompt refinements based on real-world litigation use
- Jurisdiction adaptations (Germany, Austria, France, common law systems)
- Additional litigation patterns from practicing lawyers
- Adversarial testing — try to break the prompts, find the blind spots

## Disclaimer

This repository publishes methodology, not legal advice. All outputs from these prompts and tools must be reviewed by qualified legal professionals. AI-generated analysis should never be relied upon without verification by a licensed attorney admitted in the relevant jurisdiction.

---

*"Unmix knowledge from judgment. Charge only for the judgment. The knowledge belongs to no one."*
