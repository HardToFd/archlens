# PRD Arch Diff (v2.2)

[![CI](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml/badge.svg)](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml)
[![Live Demos](https://img.shields.io/badge/Live%20Demos-18%20Languages%20HTML%20Gallery-0ea5e9.svg)](https://hardtofd.github.io/prd-arch-diff/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B%20stdlib%20only-3776AB.svg)](./scripts/extract_diff_summary.py)

**Deterministic, 100% offline animated architecture diff diagrams & PR/MR handoffs for AI-assisted code review — across all major programming languages.**

Pure Python 3 standard library · Zero third-party dependencies · Zero CDN · GitHub (`#diff-<sha256>`) & GitLab (`#<sha1>`) native diff anchors.

---

## Why `prd-arch-diff`?

When AI writes multi-file or multi-repo changes, reviewers struggle less with line-level syntax and more with **system-level verification**:
- *Did the diagram omit any changed files?* -> **`--strict-coverage`** enforces 100% deterministic reconciliation against `git diff` (exits with code `2` on any uncovered file).
- *How does the architecture evolve?* -> **Multi-stage animations** (`Before -> Removed -> Modified/DDL -> Added -> After`, `migration`, and `lineage`) plus **Hold-to-Compare Before** replace static Mermaid charts.
- *Did all PRD acceptance criteria land?* -> **PRD Spotlight Pills** highlight mapped nodes/edges and verify status (`pass` / `warn` / `gap`).
- *Were any cross-module dependencies overlooked?* -> **Path-accurate multi-language static dependency hints (`edge_hints`)** scan imports, package directories, `#include`s, same-package JVM/C#/PHP/Swift references, and SQL table lineage.
- *Can it run in air-gapped / private environments?* -> Single-file offline HTML with inline SVG/CSS/JS and zero external network requests.

## Key Capabilities

- **Zero-crossing orthogonal routing engine**: Automatic `layered` (top-to-bottom, with dedicated left layer rail, adaptive same-layer label gaps, and outer skip/feedback highways) and `pipeline` (left-to-right) layout, 4-side port allocation, 2D label collision avoidance, and pixel-fitted text.
- **6-tier semantic SVG layer hierarchy & interactive controls**: Strict z-order (`L0` swimlane bands -> `L1` base edges -> `L2` elevated risk edges -> `L3` anchor/guard nodes -> `L4` elevated changed nodes -> `L5` edge labels), per-layer visibility toggles, clickable swimlane layer spotlights, and click-node neighborhood focus.
- **GitHub & GitLab dual-platform anchors**: Automatically detects `github.com` (`#diff-<sha256>`) vs GitLab (`#<sha1>`) from `git remote get-url origin` or `--pr-url` / `--mr-url`.
- **Full programming language support (18 ecosystems)**: Extracts symbols, language breakdown (`languages`), path-accurate `edge_hints`, and lockfile/codegen boilerplate across **Rust, Go, TypeScript/JavaScript, Python, Java, Kotlin, Scala, C++, C, C#/.NET, PHP, Ruby, Swift, Dart/Flutter, Elixir, SQL, Protobuf, Lua, and Shell**.
- **External `.archdiff.json` configuration**: Customize `boilerplate_patterns`, `ddl_patterns`, and `host` per repository.
- **Data warehouse first-class support**: `lineage` animation mode, table `contract` banners, `schema_delta` column chips, and brand-new DDL `only-after` stage isolation.
- **Multi-round review history**: Track `v1 -> v2 -> v3` revisions and highlight newly modified files in the latest review round.

---

## Full-Language Live Interactive HTML Showcase (18 Ecosystems)

Browse the full gallery at **[hardtofd.github.io/prd-arch-diff ↗](https://hardtofd.github.io/prd-arch-diff/)** or click any **Interactive HTML Diagram** link below to open a real, `--strict-coverage`-verified animated architecture diff directly in your browser (with working 6-tier SVG layer toggles, swimlane spotlights, Hold-to-Compare Before, and clickable GitHub `#diff-<sha256>` file chips):

| Language Stack | Example Repository | Real Commit / PR | Live Interactive HTML Diagram | Layout / Coverage |
| :--- | :--- | :--- | :--- | :--- |
| **Rust + TS + Python** | [`openai/codex`](https://github.com/openai/codex) | [`58c431d`](https://github.com/openai/codex/commit/58c431d48970ad6c3cbfba8098be01933634bbf7) ([PR #68467](https://github.com/openai/codex/pull/68467)) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/rust-codex.html) | `layered` · `20/20` ✓ |
| **Go + TSX + CUE** | [`grafana/grafana`](https://github.com/grafana/grafana) | [`7d3e4e7`](https://github.com/grafana/grafana/commit/7d3e4e7de3f0782eafb2be82f3abea6e52509684) ([PR #138956](https://github.com/grafana/grafana/pull/138956)) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/go-grafana.html) | `layered` · `30/30` ✓ |
| **Java + Scala + JSON** | [`apache/kafka`](https://github.com/apache/kafka) | [`bcf27bd`](https://github.com/apache/kafka/commit/bcf27bde7e98d9d79a7dcf0439ce6b31ce89481a) ([PR #24531](https://github.com/apache/kafka/pull/24531)) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/java-kafka.html) | `layered` · `27/27` ✓ |
| **Python** | [`apache/airflow`](https://github.com/apache/airflow) | [`76594a1`](https://github.com/apache/airflow/commit/76594a13f27bca10b1a74dc08b829419f7563847) (#78210) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/python-airflow.html) | `layered` · `4/4` ✓ |
| **TypeScript / JS** | [`microsoft/TypeScript`](https://github.com/microsoft/TypeScript) | [`f191c11`](https://github.com/microsoft/TypeScript/commit/f191c11d34751f5e5a78d11a2e4a7fbc76265e51) (#65977) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/typescript-ts.html) | `pipeline` · `7/7` ✓ |
| **C++** | [`duckdb/duckdb`](https://github.com/duckdb/duckdb) | [`91843ab`](https://github.com/duckdb/duckdb/commit/91843abe6b86244aefe63c4820602215a456c309) (#30462) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/cpp-duckdb.html) | `layered` · `4/4` ✓ |
| **C** | [`redis/redis`](https://github.com/redis/redis) | [`6231fc2`](https://github.com/redis/redis/commit/6231fc2f6665a2218cda3b8d42ec0c80f4236343) (#16399) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/c-redis.html) | `layered` · `7/7` ✓ |
| **C# / .NET** | [`dotnet/aspnetcore`](https://github.com/dotnet/aspnetcore) | [`1244a9f`](https://github.com/dotnet/aspnetcore/commit/1244a9feb3d2ca23f37646e9a7c019c14a8893ac) (#70081) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/csharp-aspnetcore.html) | `layered` · `5/5` ✓ |
| **PHP** | [`laravel/framework`](https://github.com/laravel/framework) | [`14ff938`](https://github.com/laravel/framework/commit/14ff93840fd4352f90bcab2a5601c797b82de233) (#62954) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/php-laravel.html) | `layered` · `3/3` ✓ |
| **Kotlin** | [`ktorio/ktor`](https://github.com/ktorio/ktor) | [`e1b99b9`](https://github.com/ktorio/ktor/commit/e1b99b97f972d7fb087852cf41917ccd34bd40fe) (#6045) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/kotlin-ktor.html) | `layered` · `20/20` ✓ |
| **Ruby** | [`rails/rails`](https://github.com/rails/rails) | [`95057c8`](https://github.com/rails/rails/commit/95057c8d82c23e6bd0b7afc82227531d5f9e7f91) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/ruby-rails.html) | `layered` · `5/5` ✓ |
| **Swift** | [`vapor/vapor`](https://github.com/vapor/vapor) | [`0740c65`](https://github.com/vapor/vapor/commit/0740c65b45c0dd9db20286e252d59359e4d20059) (#3590) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/swift-vapor.html) | `layered` (Add+Del+Mod) · `24/24` ✓ |
| **Dart / Flutter** | [`flutter/flutter`](https://github.com/flutter/flutter) | [`654165b`](https://github.com/flutter/flutter/commit/654165be994f484c58e07bf3636763ec0b4bbb57) (#194173) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/dart-flutter.html) | `layered` · `4/4` ✓ |
| **Elixir** | [`phoenixframework/phoenix`](https://github.com/phoenixframework/phoenix) | [`296abf4`](https://github.com/phoenixframework/phoenix/commit/296abf422aa71ac9c36605e5af8fa747b421ffc1) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/elixir-phoenix.html) | `layered` · `7/7` ✓ |
| **SQL / Data Warehouse** | [`dbt-labs/jaffle-shop`](https://github.com/dbt-labs/jaffle-shop) | [`8285cfc`](https://github.com/dbt-labs/jaffle-shop/commit/8285cfc0972acb823495a61552a8ae356ac9bbe7) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/sql-dbt-lineage.html) | `pipeline / lineage` · `4/4` ✓ |
| **Protobuf** | [`envoyproxy/data-plane-api`](https://github.com/envoyproxy/data-plane-api) | [`9750c5b`](https://github.com/envoyproxy/data-plane-api/commit/9750c5b1627a763523a14ba953f02936c51fe22c) (#49757) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/protobuf-envoy.html) | `pipeline` · `3/3` ✓ |
| **Lua** | [`Kong/kong`](https://github.com/Kong/kong) | [`6605dd8`](https://github.com/Kong/kong/commit/6605dd81630d5f239514cf0dcdf77b51b878bd24) (#15046) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/lua-kong.html) | `layered` · `11/11` ✓ |
| **Shell** | [`nvm-sh/nvm`](https://github.com/nvm-sh/nvm) | [`2c3c814`](https://github.com/nvm-sh/nvm/commit/2c3c81460220c3164d991cfcd68f130dc85e25e2) (v0.42.0) | [**Open Interactive HTML ↗**](https://hardtofd.github.io/prd-arch-diff/demos/shell-nvm.html) | `pipeline` · `4/4` ✓ |

> **Try any example locally in 10 seconds** (blobless shallow clone — zero full repo download):
> ```bash
> git clone --depth 15 --filter=blob:none --no-checkout https://github.com/apache/kafka.git /tmp/kafka
> python3 scripts/extract_diff_summary.py --repo kafka=/tmp/kafka::bcf27bd~1..bcf27bd -o arch-diff-out/diff-summary.json
> ```

---

## Directory Layout

```text
prd-arch-diff/
├── LICENSE                          # MIT License
├── README.md                        # Quickstart, multi-language showcase & CI guide
├── SKILL.md                         # Agent Skill entry point (Codex / Antigravity / Claude Code)
├── agents/openai.yaml               # Codex UI metadata
├── scripts/
│   ├── extract_diff_summary.py      # Multi-repo polyglot diff + static dependency hint extractor
│   ├── render_arch_diff.py          # Zero-CDN offline animated HTML & PR/MR Markdown renderer
│   └── test_prd_arch_diff.py        # Standalone unit test suite (17 tests)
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

Clone or copy `prd-arch-diff/` into your coding agent's skills directory:

- **Codex**: `git clone https://github.com/HardToFd/prd-arch-diff.git ~/.codex/skills/prd-arch-diff`
- **Antigravity (Workspace)**: `git clone https://github.com/HardToFd/prd-arch-diff.git <REPO>/.agents/skills/prd-arch-diff`
- **Antigravity (Global)**: `git clone https://github.com/HardToFd/prd-arch-diff.git ~/.gemini/config/skills/prd-arch-diff`
- **Claude Code**: `git clone https://github.com/HardToFd/prd-arch-diff.git ~/.claude/skills/prd-arch-diff`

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
