# PRD Arch Diff (v2.1)

**Deterministic, 100% offline animated architecture diff diagrams & PR/MR handoffs for AI-assisted code review.**

Pure Python 3 standard library · Zero third-party dependencies · Zero CDN · GitHub & GitLab native diff anchors.

---

## Why `prd-arch-diff`?

When AI writes multi-file or multi-repo changes, reviewers struggle less with line-level syntax and more with **system-level verification**:
- *Did the diagram omit any changed files?* -> **`--strict-coverage`** enforces 100% deterministic reconciliation against `git diff` (exits with code `2` on any uncovered file).
- *How does the architecture evolve?* -> **Multi-stage animations** (`Before -> Removed -> Modified/DDL -> Added -> After`, `migration`, and `lineage`) plus **Hold-to-Compare Before** replace static Mermaid charts.
- *Did all PRD acceptance criteria land?* -> **PRD Spotlight Pills** highlight mapped nodes/edges and verify status (`pass` / `warn` / `gap`).
- *Were any cross-module dependencies overlooked?* -> **Static dependency hints (`edge_hints`)** scan code imports and SQL table references to surface unmapped edges.
- *Can it run in air-gapped / private environments?* -> Single-file offline HTML with inline SVG/CSS/JS and zero external network requests.

## Key Capabilities

- **Zero-crossing orthogonal routing engine**: Automatic `layered` (top-to-bottom, with outer skip/feedback highways) and `pipeline` (left-to-right) layout, 4-side port allocation, 2D label collision avoidance, and pixel-fitted text.
- **6-tier semantic SVG layer hierarchy & interactive layer controls**: Strict z-order (`L0` swimlane bands -> `L1` base edges -> `L2` elevated risk edges -> `L3` anchor/guard nodes -> `L4` elevated changed nodes -> `L5` edge labels), per-layer visibility toggles, clickable swimlane layer spotlights, and click-node neighborhood focus.
- **GitHub & GitLab dual-platform anchors**: Automatically detects `github.com` (`#diff-<sha256>`) vs GitLab (`#<sha1>`) from `git remote get-url origin` or `--pr-url` / `--mr-url`.
- **Multi-language symbol & SQL column extraction**: Supports Go, Python, PHP, TypeScript/JavaScript, Java, Rust, and SQL DDL (`CREATE/ALTER TABLE`, `CREATE VIEW`, column `+`/`-` deltas).
- **External `.archdiff.json` configuration**: Customize `boilerplate_patterns`, `ddl_patterns`, and `host` per repository.
- **Data warehouse first-class support**: `lineage` animation mode, table `contract` banners, `schema_delta` column chips, and brand-new DDL `only-after` stage isolation.
- **Multi-round review history**: Track `v1 -> v2 -> v3` revisions and highlight newly modified files in the latest review round.

## Directory Layout

```text
prd-arch-diff/
├── LICENSE                          # MIT License
├── README.md                        # Quickstart, installation & CI guide
├── SKILL.md                         # Agent Skill entry point (Codex / Antigravity / Claude Code)
├── agents/openai.yaml               # Codex UI metadata
├── scripts/
│   ├── extract_diff_summary.py      # Multi-repo deterministic diff + dependency hint extractor
│   ├── render_arch_diff.py          # Zero-CDN offline animated HTML & PR/MR Markdown renderer
│   └── test_prd_arch_diff.py        # Standalone unit test suite (12 tests)
├── references/
│   └── spec-schema.md               # Complete arch-diff.json & .archdiff.json reference
├── examples/
│   ├── layered-service.json         # Service layered architecture example
│   ├── pipeline-lineage.json        # Data warehouse lineage example
│   └── archdiff.config.example.json # Example repository .archdiff.json
└── ci/
    ├── github-actions-arch-diff.yml # GitHub Actions PR comment + artifact workflow
    └── gitlab-ci-arch-diff.yml      # GitLab CI artifact & handoff workflow
```

## 30-Second Quickstart

Run unit tests and render both built-in examples:

```bash
python3 scripts/test_prd_arch_diff.py -v
python3 scripts/render_arch_diff.py --spec examples/layered-service.json -o preview-layered.html --pr-summary preview-layered.md
python3 scripts/render_arch_diff.py --spec examples/pipeline-lineage.json -o preview-lineage.html --pr-summary preview-lineage.md
```

Run on your own repository:

```bash
python3 scripts/extract_diff_summary.py \
  --repo my-app=/path/to/repo::main..HEAD \
  -o ./arch-diff-out/diff-summary.json

# Author ./arch-diff-out/arch-diff.json (or let your AI agent generate it via SKILL.md)

python3 scripts/render_arch_diff.py \
  --spec ./arch-diff-out/arch-diff.json \
  --diff-summary ./arch-diff-out/diff-summary.json \
  --strict-coverage \
  -o ./arch-diff-out/arch-diff-v1.html \
  --pr-summary ./arch-diff-out/pr-handoff-v1.md
```

## Install as an Agent Skill

Copy `prd-arch-diff/` into your coding agent's skills directory:

- **Codex**: `~/.codex/skills/prd-arch-diff/`
- **Antigravity (Workspace)**: `<REPO>/.agents/skills/prd-arch-diff/`
- **Antigravity (Global)**: `~/.gemini/config/skills/prd-arch-diff/`
- **Claude Code**: `~/.claude/skills/prd-arch-diff/`

## Repository Configuration (`.archdiff.json`)

Place an optional `.archdiff.json` at the root of any repository (see `examples/archdiff.config.example.json`):

```json
{
  "host": "github",
  "boilerplate_patterns": [
    "(^|/)generated/.*\\.ts$",
    "\\.snap$"
  ],
  "ddl_patterns": [
    "(^|/)db/schema\\.rb$"
  ]
}
```

## CI / PR Automation

- **GitHub Actions**: Copy `ci/github-actions-arch-diff.yml` to `.github/workflows/arch-diff.yml`.
- **GitLab CI**: Include or adapt `ci/gitlab-ci-arch-diff.yml` in `.gitlab-ci.yml`.
