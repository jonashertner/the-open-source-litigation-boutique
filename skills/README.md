# Skills

Claude Code / Cowork skill package. Wraps the prompts with auto-triggering, MCP connections to Swiss legal databases, and slash commands.

## Coming After Prompts

Will adopt the Anthropic plugin format:
```
skills/
├── .claude-plugin/plugin.json
├── .mcp.json                    # entscheidsuche.ch + fedlex connections
├── commands/                    # Slash commands
│   ├── assess.md               # /toslb:assess — case assessment
│   ├── research.md             # /toslb:research — legal research
│   ├── review.md               # /toslb:review — adversarial review
│   └── draft.md                # /toslb:draft — produce a filing
└── skills/                     # Auto-triggered domain knowledge
    ├── swiss-litigation/SKILL.md
    ├── legal-research/SKILL.md
    └── legal-drafting/SKILL.md
```

## MCP Connections

- **entscheidsuche.ch** — 844K+ Swiss court decisions via Elasticsearch
- **fedlex.admin.ch** — All federal legislation via SPARQL endpoint
