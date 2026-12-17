# PRD Arch Diff (v2.2)

[![CI](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml/badge.svg)](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml)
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

## Full-Language Support & Real-World Open-Source Commit Examples

Every row below links directly to a **real open-source commit** and its **`prd-arch-diff`-generated GitHub `#diff-<sha256>` file-anchor jump** (click **Diff Anchor Jump** to land straight on the target file diff on GitHub):

| Language Stack | Example Repository | Real Commit / PR | Key File Diff Anchor Jump (`#diff-<sha256>`) | Dependency & Boilerplate Support |
| :--- | :--- | :--- | :--- | :--- |
| **Rust + TS + Python** | [`openai/codex`](https://github.com/openai/codex) | [`58c431d`](https://github.com/openai/codex/commit/58c431d48970ad6c3cbfba8098be01933634bbf7) ([PR #68467](https://github.com/openai/codex/pull/68467), 20 files) | [`catalog_processor.rs ↗`](https://github.com/openai/codex/pull/68467/files#diff-c88fb5411b47d86ffbe478941aaefb3c5f5b047a7d95d7ef2e2ade2ad68444fd) | Cross-crate `use pkg::{A, B}`, `impl` symbols, `Cargo.lock`, `MODULE.bazel.lock`, `.zst` |
| **Go + TSX + CUE** | [`grafana/grafana`](https://github.com/grafana/grafana) | [`7d3e4e7`](https://github.com/grafana/grafana/commit/7d3e4e7de3f0782eafb2be82f3abea6e52509684) ([PR #138956](https://github.com/grafana/grafana/pull/138956), 30 files) | [`writer.go ↗`](https://github.com/grafana/grafana/pull/138956/files#diff-97e069f300561d8e4b2b858da7c35434b9398f88cd814f2e3e42373390da84c2) | Go package-dir suffix matching (zero stdlib noise), `go.sum`, `*.pb.go`, `*_gen.*` |
| **Java + Scala + JSON** | [`apache/kafka`](https://github.com/apache/kafka) | [`bcf27bd`](https://github.com/apache/kafka/commit/bcf27bde7e98d9d79a7dcf0439ce6b31ce89481a) ([PR #24531](https://github.com/apache/kafka/pull/24531), 27 files) | [`BrokerLifecycleManager.java ↗`](https://github.com/apache/kafka/pull/24531/files#diff-e8acb5294fc5e8bac168aba91fd25eeb158b9b3e2c162267df49cceea9eefaea) | JVM cross-package `import`/`import static`, Java↔Scala interop, same-package refs, `gradle.lockfile` |
| **Python** | [`apache/airflow`](https://github.com/apache/airflow) | [`748029a`](https://github.com/apache/airflow/commit/748029a2351bce92b8b77fea8dfac42ee3d0b26a) (#78060) | [`dag_command.py ↗`](https://github.com/apache/airflow/commit/748029a2351bce92b8b77fea8dfac42ee3d0b26a#diff-b28357c8748ec828697a10b2d785bffea845397916d410da18e0265b54155867) | Dotted `from pkg.mod import` path suffix, `async def`, `poetry.lock`, `uv.lock`, `*_pb2.py` |
| **TypeScript / JS** | [`microsoft/TypeScript`](https://github.com/microsoft/TypeScript) | [`b7dbe4c`](https://github.com/microsoft/TypeScript/commit/b7dbe4cb744bcc727f304952257b598c750c3970) (#65973) | [`transport.ts ↗`](https://github.com/microsoft/TypeScript/commit/b7dbe4cb744bcc727f304952257b598c750c3970#diff-4164574faa79eb1b42fabf12b4ce9a22c94d3ffc9aba2bac666720e3a3ec8b97) | Relative `./`/`../` & aliased `import`/`export ... from`/`require`, `*.gen.ts`, lockfiles |
| **C++** | [`duckdb/duckdb`](https://github.com/duckdb/duckdb) | [`91843ab`](https://github.com/duckdb/duckdb/commit/91843abe6b86244aefe63c4820602215a456c309) (#30462, 4 files) | [`list_matcher.hpp ↗`](https://github.com/duckdb/duckdb/commit/91843abe6b86244aefe63c4820602215a456c309#diff-9b697ab864ea573603954d43f36bd5957506749cf52432db486cbc376ee14438) | `#include "..."`/`<...>` relative & project header suffix, `class`/`struct`/`namespace`, `*.pb.cc` |
| **C** | [`redis/redis`](https://github.com/redis/redis) | [`3265c9f`](https://github.com/redis/redis/commit/3265c9f52ca35a0a8c8198073be947fb81a01b2a) (#15728) | [`vector.c ↗`](https://github.com/redis/redis/commit/3265c9f52ca35a0a8c8198073be947fb81a01b2a#diff-d1913f7376be639b02e96c98895f96726df7d5f8abcd4e9331ed4f6c63f95c25) | Quoted/project `#include` header resolution (skips stdlib `<stdio.h>`), `struct`/`enum`/`typedef` |
| **C# / .NET** | [`dotnet/aspnetcore`](https://github.com/dotnet/aspnetcore) | [`5b086fa`](https://github.com/dotnet/aspnetcore/commit/5b086faee321195612410395408208f3751866cb) (#70988) | [`HttpProtocol.FeatureCollection.cs ↗`](https://github.com/dotnet/aspnetcore/commit/5b086faee321195612410395408208f3751866cb#diff-8143fc1dc3e53bb2ed62445f224353c838dba24c55b08913d5053048dea9b533) | `using` & same-namespace class refs, `record`/`partial class`, `packages.lock.json`, `*.Designer.cs` |
| **PHP** | [`laravel/framework`](https://github.com/laravel/framework) | [`3a1acde`](https://github.com/laravel/framework/commit/3a1acde1ef2c36dddc4b156af8e48cc973a53ff7) | [`CompiledRouteCollection.php ↗`](https://github.com/laravel/framework/commit/3a1acde1ef2c36dddc4b156af8e48cc973a53ff7#diff-f3105155cbac4f0aa11d9f85567e8158024cacdf28492bfdcc151611e4885a37) | PSR-4 `use Foo\Bar\{A, B}` path matching + same-namespace refs, `composer.lock` |
| **Kotlin** | [`ktorio/ktor`](https://github.com/ktorio/ktor) | [`7f34281`](https://github.com/ktorio/ktor/commit/7f34281b5777d137ec319a2b73a800ade35a8326) (#6094) | [`SessionTrackerById.kt ↗`](https://github.com/ktorio/ktor/commit/7f34281b5777d137ec319a2b73a800ade35a8326#diff-03d4c9ef898a1c00297e90ee93feaabfeb94865dfc36766558ced5ed939809c5) | Kotlin `fun`/`data class`/`sealed class`/`object`, JVM interop & same-package refs |
| **Ruby** | [`rails/rails`](https://github.com/rails/rails) | [`e41c3fb`](https://github.com/rails/rails/commit/e41c3fbbc737392ff99d4e721b6fd2e9f2636b2d) (3 files) | [`query_intent.rb ↗`](https://github.com/rails/rails/commit/e41c3fbbc737392ff99d4e721b6fd2e9f2636b2d#diff-11132332b3c06013fb411af96b2ed3d4fc618493a31fc3e3f7714f9eaacd24d1) | `require_relative` exact resolution + `require` path suffix, `module`/`class`/`def`, `Gemfile.lock` |
| **Swift** | [`vapor/vapor`](https://github.com/vapor/vapor) | [`0740c65`](https://github.com/vapor/vapor/commit/0740c65b45c0dd9db20286e252d59359e4d20059) (#3590, 24 files) | [`Package.swift ↗`](https://github.com/vapor/vapor/commit/0740c65b45c0dd9db20286e252d59359e4d20059#diff-f913940c58e8744a2af1c68b909bb6383e49007e6c5a12fb03104a9006ae677e) | `actor`/`protocol`/`struct`/`extension`, same-module type refs, `Package.resolved`, `Podfile.lock` |
| **Dart / Flutter** | [`flutter/flutter`](https://github.com/flutter/flutter) | [`dcdc7c8`](https://github.com/flutter/flutter/commit/dcdc7c87c30b1d5a10f48e095f252dc0877d0c11) (#195398) | [`table_border.dart ↗`](https://github.com/flutter/flutter/commit/dcdc7c87c30b1d5a10f48e095f252dc0877d0c11#diff-5886128aa67a8c406e51d231d884dbecf75bc9046ec688425ab663a6048b6eb6) | `package:` & relative `import`/`export`/`part`, `mixin`/`typedef`, `pubspec.lock`, `*.g.dart` |
| **Elixir** | [`phoenixframework/phoenix`](https://github.com/phoenixframework/phoenix) | [`b962e71`](https://github.com/phoenixframework/phoenix/commit/b962e71f36a160fc6312781a15db541bbaf43e83) (#6946) | [`phx.gen.live.ex ↗`](https://github.com/phoenixframework/phoenix/commit/b962e71f36a160fc6312781a15db541bbaf43e83#diff-d7606fa124cc9001634933fe96ab3fdf7780ab95b5411ceb03b211b1713c626b) | `defmodule`/`defp`, `alias`/`import`/`use` CamelCase-to-snake path match, `mix.lock` |
| **SQL / Data Warehouse** | [`dbt-labs/jaffle-shop`](https://github.com/dbt-labs/jaffle-shop) | [`8285cfc`](https://github.com/dbt-labs/jaffle-shop/commit/8285cfc0972acb823495a61552a8ae356ac9bbe7) (4 files) | [`metricflow_time_spine.sql ↗`](https://github.com/dbt-labs/jaffle-shop/commit/8285cfc0972acb823495a61552a8ae356ac9bbe7#diff-de955aa4fe7a99523a64abb4c7ebb64fa16e95ba6a42e3d786b53abf8d1ced42) | `CREATE`/`ALTER TABLE`/`VIEW`, `sql_columns` `+`/`-` deltas, `FROM`/`JOIN`/`INTO` lineage |
| **Protobuf** | [`envoyproxy/data-plane-api`](https://github.com/envoyproxy/data-plane-api) | [`de15973`](https://github.com/envoyproxy/data-plane-api/commit/de1597342ddaeba68a7dde5775728a03ce6a6839) (#48669) | [`lua.proto ↗`](https://github.com/envoyproxy/data-plane-api/commit/de1597342ddaeba68a7dde5775728a03ce6a6839#diff-9c60a8216ed71fb87972bd1d35888d7dbf92d75cf24409d432c408496726322e) | `message`/`service`/`rpc` symbols + `import "...proto";` cross-file references |
| **Lua** | [`Kong/kong`](https://github.com/Kong/kong) | [`6605dd8`](https://github.com/Kong/kong/commit/6605dd81630d5f239514cf0dcdf77b51b878bd24) (#15046, 11 files) | [`01-access_spec.lua ↗`](https://github.com/Kong/kong/commit/6605dd81630d5f239514cf0dcdf77b51b878bd24#diff-4b260092e59703450d80fd33c431c7e196d07992ead23ea37ad53e70e727276b) | `require("a.b.c")` dotted module path resolution + `function` symbols |
| **Shell** | [`nvm-sh/nvm`](https://github.com/nvm-sh/nvm) | [`2c3c814`](https://github.com/nvm-sh/nvm/commit/2c3c81460220c3164d991cfcd68f130dc85e25e2) (4 files) | [`install.sh ↗`](https://github.com/nvm-sh/nvm/commit/2c3c81460220c3164d991cfcd68f130dc85e25e2#diff-043df5bdbf6639d7a77e1d44c5226fd7371e5259a1e4df3a0dd5d64c30dca44f) | `source ./file.sh` / `. ./file.sh` relative resolution |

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
