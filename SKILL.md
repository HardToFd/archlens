---
name: prd-arch-diff
description: >-
  Generate 100% offline, zero-dependency animated architecture diff HTML diagrams
  and GitHub PR / GitLab MR review handoffs from single- or multi-repo git diffs.
  Use when visualizing architecture changes across services or data warehouses,
  reconciling PRD acceptance items against diffs with 100% strict file coverage,
  verifying static dependency edge hints, or tracking multi-round review revisions.
license: MIT
metadata:
  version: "2.2.0"
  baseline: "oss"
  runtime: "python3-stdlib"
---

# PRD Arch Diff (v2.2 Open-Source Edition)

Turn multi-repo `git diff` ranges and requirement checklists into **100% offline, zero-CDN animated architecture diff HTML** (`arch-diff-vN.html`) plus concise **GitHub PR / GitLab MR handoff Markdown** (`pr-handoff-vN.md`), using only the Python 3 standard library.

## Core Principles

1. **Never hand-write HTML, CSS, or SVG coordinates.** Emit a compact ~80-120 line `arch-diff.json` spec (~1,200-2,000 output tokens) and let `scripts/render_arch_diff.py` compute zero-card-crossing orthogonal routing, 4-side port allocation, 2D label collision avoidance, and multi-stage animation.
2. **100% deterministic file coverage.** Every changed file from `extract_diff_summary.py` must be mapped to either a node's `files[]` or a `muted_files[]` boilerplate bucket. Always render with `--strict-coverage` (exit code `2` on any uncovered file).
3. **Cross-check static dependency hints.** Inspect `edge_hints[]` in `diff-summary.json` and `unmapped_edge_hints` in renderer output so implicit cross-module or SQL table dependencies are not missed.
4. **Keep generated artifacts out of target branches.** Write outputs to a local folder (e.g. `./arch-diff-out/` or CI artifacts) unless a team explicitly stores review specs.

## 3-Step Workflow

Resolve script paths relative to this skill directory (`<SKILL_DIR>/scripts/...`).

### Step 1: Extract Deterministic Multi-Repo Diff Summary

```bash
python3 <SKILL_DIR>/scripts/extract_diff_summary.py \
  --repo app=/path/to/repo::BASE_SHA..HEAD_SHA \
  -o ./arch-diff-out/diff-summary.json
```

Windows PowerShell:

```powershell
python <SKILL_DIR>/scripts/extract_diff_summary.py `
  --repo app=D:\path\to\repo::BASE_SHA..HEAD_SHA `
  -o ./arch-diff-out/diff-summary.json
```

Key options:
- **Multi-repo**: Repeat `--repo NAME=PATH::BASE..HEAD` for each repository. Always use `::` on Windows.
- **GitHub & GitLab auto-detection**: Reads `git remote get-url origin` and automatically generates GitHub `/compare/<base>...<head>#diff-<sha256>` or GitLab `/compare/<base>...<head>#<sha1>` links. Pass `--pr-url NAME=<URL>` (or `--mr-url`) for direct PR `/files#diff-<sha256>` or MR `/diffs#<sha1>` anchors, or `--host github|gitlab` to override.
- **External config (`.archdiff.json`)**: Auto-loaded from the repository root (or passed via `--config`) to declare project-specific `boilerplate_patterns`, `ddl_patterns`, and `host`. See [examples/archdiff.config.example.json](./examples/archdiff.config.example.json).
- **Review iterations**: Pass `--prev-summary <prev-diff-summary.json>` (or `--prev-ref NAME=PREV_SHA`) to tag newly modified files with `in_latest_rework: true`.
- **Static dependency hints (polyglot)**: Automatically scans changed files across Go, Rust, TS/JS, Python, Java/Kotlin/Scala, C/C++, C#, PHP, Ruby, Swift, Dart, Elixir, Protobuf, Lua, Shell, and SQL to emit `edge_hints[]` and per-repo `languages` counts (disable with `--no-edge-hints`).

### Step 2: Author Compact `arch-diff.json`

Read `diff-summary.json` and requirements/PRD, then author `arch-diff.json` with **6-14 module-level nodes**:

| Scenario | `layout` | `animation_mode` | Stages |
| :--- | :--- | :--- | :--- |
| Service / API layered architecture | `layered` | `standard` | Before -> Removed -> Modified/DDL -> Added -> After |
| Streaming / dual-write migration | `pipeline` | `migration` | Legacy -> 1. Dual-Write / New Path -> 2. Cutover & Sunset -> Steady State |
| Data warehouse modeling (ODS -> DWD -> DWS -> VIEW) | `pipeline` | `lineage` | Legacy -> 1. Table & DDL Changes -> 2. Metric & Lineage Impact -> Steady State |

Authoring checklist:
- **`nodes[].state`**: `untouched`, `guard` (zero-change regression boundary), `removed`, `modified`, `ddl` (brand-new tables set `is_new: true` or auto-detected from `git_status == "A"`), `added`.
- **`edges[].risk`**: Mark at most **1-3** high-judgment amber risk edges with a concise `label`.
- **`prd_items[]`**: Map each requirement to a spotlight pill (`status`: `pass` | `warn` | `gap`, plus `requirement`, `actual`, `verify`, and `nodes[]`).
- **`pre_deploy_alerts[]`**: Add red-light banners for DDL order, cutover sequence, backfills, or `NOT_RUN` tests; leave `[]` if none.
- **`muted_files[]`**: Group `category == "boilerplate"` files into mute buckets to keep coverage at 100%.
- **Data warehouse extras**: Attach `contract` and `schema_delta[]` (`{op: "+"|"-"|"~", col, note}`) on table nodes.
- **Revision chain**: Increment `v1` -> `v2` -> `v3` across review rounds and append `rework_history[]`.

For full schema and CLI details, read [references/spec-schema.md](./references/spec-schema.md) and inspect [examples/layered-service.json](./examples/layered-service.json) or [examples/pipeline-lineage.json](./examples/pipeline-lineage.json).

### Step 3: Render Offline HTML & PR/MR Handoff Summary

```bash
python3 <SKILL_DIR>/scripts/render_arch_diff.py \
  --spec ./arch-diff-out/arch-diff.json \
  --diff-summary ./arch-diff-out/diff-summary.json \
  --version v1 \
  --rework-id initial \
  --strict-coverage \
  -o ./arch-diff-out/arch-diff-v1.html \
  --pr-summary ./arch-diff-out/pr-handoff-v1.md
```

- Confirm stdout JSON reports `"coverage_ok": true` and `"uncovered_count": 0`.
- Check `"unmapped_edge_hints"`; if a real cross-module dependency was missed, add the edge and re-render.
- For CI automation templates, inspect [ci/github-actions-arch-diff.yml](./ci/github-actions-arch-diff.yml) and [ci/gitlab-ci-arch-diff.yml](./ci/gitlab-ci-arch-diff.yml).

## Verification & Self-Test

```bash
python3 <SKILL_DIR>/scripts/test_prd_arch_diff.py -v
```
