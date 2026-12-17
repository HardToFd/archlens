# PRD Arch Diff (v2.2)

**English** | [**简体中文**](./README.zh-CN.md)

[![CI](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml/badge.svg)](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml)
[![Live Demos EN](https://img.shields.io/badge/Live%20Demos-18%20Languages%20(EN)-0ea5e9.svg)](https://hardtofd.github.io/prd-arch-diff/)
[![Live Demos ZH](https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E7%A4%BA%E4%BE%8B-18%20%E8%AF%AD%E8%A8%80%20(%E4%B8%AD%E6%96%87)-38bdf8.svg)](https://hardtofd.github.io/prd-arch-diff/index.zh.html)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B%20stdlib%20only-3776AB.svg)](./scripts/extract_diff_summary.py)

**Deterministic, 100% offline animated architecture diff diagrams & PR/MR handoffs for AI-assisted code review — across all major programming languages, in both English and Chinese.**

Pure Python 3 standard library · Zero third-party dependencies · Zero CDN · Built-in EN / 中文 i18n · GitHub (`#diff-<sha256>`) & GitLab (`#<sha1>`) native diff anchors.

---

## Why `prd-arch-diff`?

When AI writes multi-file or multi-repo changes, reviewers struggle less with line-level syntax and more with **system-level verification**:
- *Did the diagram omit any changed files?* -> **`--strict-coverage`** enforces 100% deterministic reconciliation against `git diff` (exits with code `2` on any uncovered file).
- *How does the architecture evolve?* -> **Multi-stage animations** (`Before -> Removed -> Modified/DDL -> Added -> After`, `migration`, and `lineage`) plus **Hold-to-Compare Before** replace static Mermaid charts.
- *Did all PRD acceptance criteria land?* -> **PRD Spotlight Pills** highlight mapped nodes/edges and verify status (`pass` / `warn` / `gap`).
- *Were any cross-module dependencies overlooked?* -> **Path-accurate multi-language static dependency hints (`edge_hints`)** scan imports, package directories, `#include`s, same-package JVM/C#/PHP/Swift references, and SQL table lineage.
- *Can it run in air-gapped / private environments?* -> Single-file offline HTML with inline SVG/CSS/JS, built-in EN / 中文 UI switching, and zero external network requests.

## Key Capabilities

- **Zero-crossing orthogonal routing engine**: Automatic `layered` (top-to-bottom, with dedicated left layer rail, adaptive same-layer label gaps, and outer skip/feedback highways) and `pipeline` (left-to-right) layout, 4-side port allocation, 2D label collision avoidance, and pixel-fitted text.
- **6-tier semantic SVG layer hierarchy & interactive controls**: Strict z-order (`L0` swimlane bands -> `L1` base edges -> `L2` elevated risk edges -> `L3` anchor/guard nodes -> `L4` elevated changed nodes -> `L5` edge labels), per-layer visibility toggles, clickable swimlane layer spotlights, and click-node neighborhood focus.
- **Native bilingual HTML & PR/MR Handoffs (`--lang en|zh|auto`)**: Automatically detects spec language or forces `en`/`zh`, embeds a live `🌐 EN / 中文` top-bar switcher (in-place UI toggle or direct link via `--alt-lang-href` to a paired translated diagram), and renders matching EN/ZH Markdown review handoffs.
- **GitHub & GitLab dual-platform anchors**: Automatically detects `github.com` (`#diff-<sha256>`) vs GitLab (`#<sha1>`) from `git remote get-url origin` or `--pr-url` / `--mr-url`.
- **Full programming language support (18 ecosystems)**: Extracts symbols, language breakdown (`languages`), path-accurate `edge_hints`, and lockfile/codegen boilerplate across **Rust, Go, TypeScript/JavaScript, Python, Java, Kotlin, Scala, C++, C, C#/.NET, PHP, Ruby, Swift, Dart/Flutter, Elixir, SQL, Protobuf, Lua, and Shell**.
- **External `.archdiff.json` configuration**: Customize `boilerplate_patterns`, `ddl_patterns`, and `host` per repository.
- **Data warehouse first-class support**: `lineage` animation mode, table `contract` banners, `schema_delta` column chips, and brand-new DDL `only-after` stage isolation.
- **Multi-round review history**: Track `v1 -> v2 -> v3` revisions and highlight newly modified files in the latest review round.

---

## Full-Language Live Interactive HTML Showcase (18 Ecosystems · EN & 中文)

Browse the full gallery in **[English ↗](https://hardtofd.github.io/prd-arch-diff/)** or **[简体中文 ↗](https://hardtofd.github.io/prd-arch-diff/index.zh.html)**, or click any **Interactive HTML Diagram** below to open a real, `--strict-coverage`-verified animated architecture diff directly in your browser (every diagram includes a top-bar `🌐 EN / 中文` button, 6-tier SVG layer toggles, swimlane spotlights, Hold-to-Compare Before, and clickable GitHub `#diff-<sha256>` file anchors):

| Language Stack | Example Repository | Real Commit / PR | Interactive HTML (EN / 中文) | Layout / Coverage |
| :--- | :--- | :--- | :--- | :--- |
| **Rust + TS + Python** | [`openai/codex`](https://github.com/openai/codex) | [`58c431d`](https://github.com/openai/codex/commit/58c431d48970ad6c3cbfba8098be01933634bbf7) ([PR #68467](https://github.com/openai/codex/pull/68467)) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/rust-codex.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/rust-codex.zh.html) | `layered` · `20/20` ✓ |
| **Go + TSX + CUE** | [`grafana/grafana`](https://github.com/grafana/grafana) | [`7d3e4e7`](https://github.com/grafana/grafana/commit/7d3e4e7de3f0782eafb2be82f3abea6e52509684) ([PR #138956](https://github.com/grafana/grafana/pull/138956)) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/go-grafana.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/go-grafana.zh.html) | `layered` · `30/30` ✓ |
| **Java + Scala + JSON** | [`apache/kafka`](https://github.com/apache/kafka) | [`bcf27bd`](https://github.com/apache/kafka/commit/bcf27bde7e98d9d79a7dcf0439ce6b31ce89481a) ([PR #24531](https://github.com/apache/kafka/pull/24531)) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/java-kafka.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/java-kafka.zh.html) | `layered` · `27/27` ✓ |
| **Python** | [`apache/airflow`](https://github.com/apache/airflow) | [`76594a1`](https://github.com/apache/airflow/commit/76594a13f27bca10b1a74dc08b829419f7563847) (#78210) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/python-airflow.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/python-airflow.zh.html) | `layered` · `4/4` ✓ |
| **TypeScript / JS** | [`microsoft/TypeScript`](https://github.com/microsoft/TypeScript) | [`f191c11`](https://github.com/microsoft/TypeScript/commit/f191c11d34751f5e5a78d11a2e4a7fbc76265e51) (#65977) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/typescript-ts.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/typescript-ts.zh.html) | `pipeline` · `7/7` ✓ |
| **C++** | [`duckdb/duckdb`](https://github.com/duckdb/duckdb) | [`91843ab`](https://github.com/duckdb/duckdb/commit/91843abe6b86244aefe63c4820602215a456c309) (#30462) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/cpp-duckdb.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/cpp-duckdb.zh.html) | `layered` · `4/4` ✓ |
| **C** | [`redis/redis`](https://github.com/redis/redis) | [`6231fc2`](https://github.com/redis/redis/commit/6231fc2f6665a2218cda3b8d42ec0c80f4236343) (#16399) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/c-redis.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/c-redis.zh.html) | `layered` · `7/7` ✓ |
| **C# / .NET** | [`dotnet/aspnetcore`](https://github.com/dotnet/aspnetcore) | [`1244a9f`](https://github.com/dotnet/aspnetcore/commit/1244a9feb3d2ca23f37646e9a7c019c14a8893ac) (#70081) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/csharp-aspnetcore.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/csharp-aspnetcore.zh.html) | `layered` · `5/5` ✓ |
| **PHP** | [`laravel/framework`](https://github.com/laravel/framework) | [`14ff938`](https://github.com/laravel/framework/commit/14ff93840fd4352f90bcab2a5601c797b82de233) (#62954) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/php-laravel.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/php-laravel.zh.html) | `layered` · `3/3` ✓ |
| **Kotlin** | [`ktorio/ktor`](https://github.com/ktorio/ktor) | [`e1b99b9`](https://github.com/ktorio/ktor/commit/e1b99b97f972d7fb087852cf41917ccd34bd40fe) (#6045) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/kotlin-ktor.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/kotlin-ktor.zh.html) | `layered` · `20/20` ✓ |
| **Ruby** | [`rails/rails`](https://github.com/rails/rails) | [`95057c8`](https://github.com/rails/rails/commit/95057c8d82c23e6bd0b7afc82227531d5f9e7f91) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/ruby-rails.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/ruby-rails.zh.html) | `layered` · `5/5` ✓ |
| **Swift** | [`vapor/vapor`](https://github.com/vapor/vapor) | [`0740c65`](https://github.com/vapor/vapor/commit/0740c65b45c0dd9db20286e252d59359e4d20059) (#3590) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/swift-vapor.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/swift-vapor.zh.html) | `layered` (Add+Del+Mod) · `24/24` ✓ |
| **Dart / Flutter** | [`flutter/flutter`](https://github.com/flutter/flutter) | [`654165b`](https://github.com/flutter/flutter/commit/654165be994f484c58e07bf3636763ec0b4bbb57) (#194173) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/dart-flutter.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/dart-flutter.zh.html) | `layered` · `4/4` ✓ |
| **Elixir** | [`phoenixframework/phoenix`](https://github.com/phoenixframework/phoenix) | [`296abf4`](https://github.com/phoenixframework/phoenix/commit/296abf422aa71ac9c36605e5af8fa747b421ffc1) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/elixir-phoenix.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/elixir-phoenix.zh.html) | `layered` · `7/7` ✓ |
| **SQL / Data Warehouse** | [`dbt-labs/jaffle-shop`](https://github.com/dbt-labs/jaffle-shop) | [`8285cfc`](https://github.com/dbt-labs/jaffle-shop/commit/8285cfc0972acb823495a61552a8ae356ac9bbe7) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/sql-dbt-lineage.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/sql-dbt-lineage.zh.html) | `pipeline / lineage` · `4/4` ✓ |
| **Protobuf** | [`envoyproxy/data-plane-api`](https://github.com/envoyproxy/data-plane-api) | [`9750c5b`](https://github.com/envoyproxy/data-plane-api/commit/9750c5b1627a763523a14ba953f02936c51fe22c) (#49757) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/protobuf-envoy.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/protobuf-envoy.zh.html) | `pipeline` · `3/3` ✓ |
| **Lua** | [`Kong/kong`](https://github.com/Kong/kong) | [`6605dd8`](https://github.com/Kong/kong/commit/6605dd81630d5f239514cf0dcdf77b51b878bd24) (#15046) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/lua-kong.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/lua-kong.zh.html) | `layered` · `11/11` ✓ |
| **Shell** | [`nvm-sh/nvm`](https://github.com/nvm-sh/nvm) | [`2c3c814`](https://github.com/nvm-sh/nvm/commit/2c3c81460220c3164d991cfcd68f130dc85e25e2) (v0.42.0) | [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/shell-nvm.html) · [**中文 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/shell-nvm.zh.html) | `pipeline` · `4/4` ✓ |

> **Try any example locally in 10 seconds** (blobless shallow clone — zero full repo download):
> ```bash
> git clone --depth 15 --filter=blob:none --no-checkout https://github.com/apache/kafka.git /tmp/kafka
> python3 scripts/extract_diff_summary.py --repo kafka=/tmp/kafka::bcf27bd~1..bcf27bd -o arch-diff-out/diff-summary.json
> ```

---

## Token Cost & Multi-Model Benchmark

Because `prd-arch-diff` splits work into **deterministic extraction (`0` LLM tokens) → AI `arch-diff.json` authoring → deterministic HTML rendering (`0` LLM tokens)**, token usage stays compact even on large multi-layer PRs.

![PRD Arch Diff 11-Model Token Cost & Latency Benchmark](./docs/assets/token-benchmark-en.svg)

### Benchmark Target & Units
- **Real Commit**: [`grafana/grafana` PR #138956 (`7d3e4e7`)](https://github.com/grafana/grafana/commit/7d3e4e7de3f0782eafb2be82f3abea6e52509684) — **Go + TSX + CUE**, **30 changed files** across 7 directory levels (`+2,380 / -281` lines, `31` extracted static `edge_hints`, `3` auto-generated `toggles_gen.*` boilerplate files).
- **Units**: Token axes use **`k tokens`** (`1k = 1,000` tokens, separating Uncached Input, Prompt Cache Read, and Output incl. thinking); Latency axis uses **`s`** (measured seconds); payload sizes use **`KB`**.
- **Stage 1 Compression (`extract_diff_summary.py`, `0` tokens)**: Raw `git diff` **`150.9 KB` (`3,546` lines)** → structured `diff-summary.json` **`39.3 KB`** (**`-74.0%` input payload reduction**).
- **Stage 3 Expansion (`render_arch_diff.py`, `0` tokens)**: Model outputs a `~5.7–18.8 KB` JSON spec → deterministically rendered into a **`~88.7–112.3 KB`** interactive animated HTML diagram (**`~6–15×` zero-token expansion**).

### 1. Single-Shot Spec Authoring (`--no-tools`, `--thinking low`, 1 turn — 8 Models)

All 8 models received the identical prompt (`spec-schema.md` `4.9 KB` + `diff-summary.json` `39.3 KB`) in a clean working directory; outputs were graded deterministically by `render_arch_diff.py --strict-coverage` and our 5-invariant SVG overlap audit:

| Model | Uncached Input | Cache Read | Output (incl. thinking) | Total Tokens | API Latency | `--strict-coverage` (1st pass) | Graph (`Nodes / Edges / Unmapped Hints`) | Visual Overlaps | Rendered HTML |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | ---: |
| **GPT-6-Luna** | 19.3k | 0 | **1.6k** | **20.9k** | 31.3s | **30/30 ✓** | `7 / 11 / 2` | **0 ✓** | 98.4 KB |
| **GPT-6.2-Astra** | 19.4k | 0 | 2.3k | 21.8k | 54.2s | **30/30 ✓** | `9 / 17 / 0` | 2 labels | 104.3 KB |
| **GPT-5.6-Luna** | 19.3k | 0 | 3.4k | 22.7k | 63.3s | 29/30 ✗ (1 missed)\* | `9 / 14 / 6` | **0 ✓** | 104.4 KB |
| **MiniMax-M4** | 21.6k | 0.2k | 5.3k | 27.2k | 44.5s | **30/30 ✓** | `8 / 12 / 0` | 1 label | 102.1 KB |
| **GPT-6.3-Astra** | 22.8k | 0 | 4.4k | 27.2k | 90.7s | **30/30 ✓** | `10 / 18 / 0` | 2 labels | 112.3 KB |
| **GPT-6.2-Sol** | 24.8k | 0 | 2.8k | 27.6k | 58.7s | **30/30 ✓** | `9 / 13 / 4` | 3 labels | 103.6 KB |
| **DeepSeek-V4-Flash** | 17.9k | 5.6k | 4.9k | 28.4k | **15.0s** | **30/30 ✓** | `9 / 14 / 6` | **0 ✓** | 104.4 KB |
| **DeepSeek-Chat** | 23.5k | 0 | 7.6k | 31.2k | 24.0s | **30/30 ✓** | `9 / 16 / 1` | **0 ✓** | 105.4 KB |

*\*`GPT-5.6-Luna` omitted 1 of 30 files (`pkg/services/ngalert/prom/groupwriter/sequences.go`) on its single-shot pass — immediately caught by `--strict-coverage` (exit code `2`) before handoff.*

### 2. Full Agent Skill Loop (Multi-Turn Tool Use: Read Schema + Read Diff + Write Spec + Run `--strict-coverage` — 3 Tiers)

End-to-end autonomous agent execution (reading files via tools, authoring `arch-diff.json`, and executing `render_arch_diff.py --strict-coverage`):

| Model Tier | Turns | Uncached Input | Cache Read | Output (incl. thinking) | Total Tokens | Wall Time | `--strict-coverage` | Graph (`Nodes / Edges / Unmapped Hints`) | Visual Overlaps |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
| **Gemini (`Flash-Lite` tier)** | 7 | **28.9k** | 75.5k | **3.0k** | **107.4k** | **12.0s** | **30/30 ✓** | `5 / 4 / 3` | **0 ✓** |
| **Gemini (`Flash` tier)** | 6 | 45.7k | 140.6k | 8.8k | 195.1k | 44.0s | **30/30 ✓** | `8 / 16 / 0` | 1 label |
| **Gemini (`Pro` tier)** | 6 | 57.6k | 164.5k | 20.7k | 242.9k | 86.0s | **30/30 ✓** | `9 / 16 / 0` | 1 label |

> **Practical takeaways from 11 real model runs**:
> - **Sweet Spot for routine PRs (`< 35s` & `< 6k` output)**: **`GPT-6-Luna`** (`20.9k` total, `1.6k` output), **`DeepSeek-V4-Flash`** (`15.0s`), and **`Gemini Flash-Lite`** (`12.0s`, `3.0k` output) all hit `30/30` strict coverage and `0` visual overlaps.
> - **Best architecture-graph fidelity at low token spend**: **`GPT-6.2-Astra`** achieved **`21.8k`** total (`2.3k` output) while mapping **all 31 static `edge_hints` with `0` unmapped hints** (`9` nodes / `17` edges); **`GPT-6.3-Astra`** produced the richest topology (`10` nodes / `18` edges / `0` unmapped hints) at higher latency (`90.7s`).
> - **Prompt caching dominates multi-turn skill loops**: Across 6–7 tool turns, **72%–75%** of cumulative input tokens hit prompt cache (`75.5k–164.5k` cached vs `28.9k–57.6k` fresh uncached input).

---

## Directory Layout

```text
prd-arch-diff/
├── LICENSE                          # MIT License
├── README.md                        # English documentation, showcase & CI guide
├── README.zh-CN.md                  # 简体中文文档、18 语言示例与使用指南
├── SKILL.md                         # Agent Skill entry point (Codex / Antigravity / Claude Code)
├── agents/openai.yaml               # Codex UI metadata
├── scripts/
│   ├── extract_diff_summary.py      # Multi-repo polyglot diff + static dependency hint extractor
│   ├── render_arch_diff.py          # Zero-CDN bilingual (EN/ZH) animated HTML & PR/MR renderer
│   └── test_prd_arch_diff.py        # Standalone unit test suite (18 tests)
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

Run unit tests and render both built-in examples (supports `--lang en`, `--lang zh`, or `--lang auto`):

```bash
python3 scripts/test_prd_arch_diff.py -v
python3 scripts/render_arch_diff.py --spec examples/layered-service.json --lang en -o preview-layered.html --pr-summary preview-layered.md
python3 scripts/render_arch_diff.py --spec examples/pipeline-lineage.json --lang zh -o preview-lineage.zh.html --pr-summary preview-lineage.zh.md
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
  --lang en \
  --strict-coverage \
  -o ./arch-diff-out/arch-diff-v1.html \
  --pr-summary ./arch-diff-out/pr-handoff-v1.md
```

Pair English & Chinese diagrams with direct top-bar switching via `--alt-lang-href`:

```bash
python3 scripts/render_arch_diff.py --spec arch-diff.en.json --lang en --alt-lang-href arch-diff.zh.html -o arch-diff.html
python3 scripts/render_arch_diff.py --spec arch-diff.zh.json --lang zh --alt-lang-href arch-diff.html -o arch-diff.zh.html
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
