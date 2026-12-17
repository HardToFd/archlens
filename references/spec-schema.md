# `arch-diff.json` & `.archdiff.json` Reference (v2.1 OSS)

Complete CLI and JSON specification for `scripts/extract_diff_summary.py` and `scripts/render_arch_diff.py`.

---

## 1. `extract_diff_summary.py` CLI

```text
python3 scripts/extract_diff_summary.py
  --repo NAME=PATH::BASE..HEAD   (required, repeatable)
  [--pr-url / --mr-url NAME=URL] (optional, repeatable; GitHub PR or GitLab MR URL)
  [--host github|gitlab]         (optional; auto-detected from origin / PR URL)
  [--config PATH]                (optional; path to .archdiff.json, also auto-discovered at repo root)
  [--prev-summary PATH]          (optional; loads each repo's head_sha as prev_ref)
  [--prev-ref NAME=SHA]          (optional, repeatable; marks in_latest_rework files)
  [--no-edge-hints]              (optional; skip lightweight static import/SQL reference scan)
  [-o / --output PATH]           (optional; defaults to stdout)
```

### Automatic behaviors
- **Dual-host diff anchors**:
  - GitHub (`github.com` or `/pull/`): `/compare/<base>...<head>#diff-<sha256(path)>` or `<pr_url>/files#diff-<sha256(path)>`.
  - GitLab (default for non-GitHub hosts): `/compare/<base>...<head>#<sha1(path)>` or `<mr_url>/diffs#<sha1(path)>`.
- **Categories**: `ddl` (`*.sql`, `migrations/`), `boilerplate` (lockfiles, `*.pb.go`, `*_pb2.py`, `mock_*.go`, `vendor/`, `node_modules/`, `dist/`, plus `.archdiff.json` custom patterns), `deleted`, `added`, `renamed`, `modified`.
- **Symbols & Polyglot Hints**: Extracts symbols, per-repo `languages` counts, and path-accurate `edge_hints[]` across Go, Rust, TypeScript/JavaScript, Python, Java/Kotlin/Scala (cross-package + same-package), C/C++ (`#include`), C# (`using` + same-namespace), PHP (PSR-4 `use` + same-namespace), Ruby (`require_relative`/`require`), Swift, Dart (`package:`/relative), Elixir, Protobuf, Lua, Shell, and SQL (`CREATE/ALTER TABLE`, `CREATE VIEW`, `sql_columns`, `FROM/JOIN/INTO`).

---

## 2. `.archdiff.json` Repository Config (Optional)

Auto-discovered from `<repo_root>/.archdiff.json` or passed via `--config`:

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

---

## 3. `render_arch_diff.py` CLI

```text
python3 scripts/render_arch_diff.py
  --spec PATH                    (required: arch-diff.json)
  -o / --output PATH             (required: standalone offline HTML path)
  [--diff-summary PATH]          (optional: diff-summary.json for coverage, stats & edge hints)
  [--pr-url / --mr-url NAME=URL] (optional, repeatable; overrides review URL per repo)
  [--pr-summary / --mr-summary]  (optional: concise PR/MR Markdown handoff output)
  [--version LABEL]              (optional: e.g. v1, v2; overrides spec.revision.version)
  [--rework-id ID]               (optional: e.g. initial, RW-001; overrides spec.revision.rework_id)
  [--strict-coverage]            (recommended: exits with code 2 if any diff file is uncovered)
```

Stdout prints a JSON summary line including `coverage_ok`, `covered_files`, `total_files`, `uncovered_count`, `edge_hints_total`, and `unmapped_edge_hints`.

---

## 4. `arch-diff.json` Top-Level Schema

```json
{
  "prd_id": "PR-128",
  "title": "Short Architecture Diff Title",
  "subtitle": "Optional concise scope subtitle",
  "layout": "layered | pipeline",
  "animation_mode": "standard | migration | lineage",
  "layer_headers": ["0. Source", "1. Service", "2. Storage"],
  "pr_urls": {
    "app": "https://github.com/org/repo/pull/128"
  },
  "revision": {
    "version": "v1",
    "rework_id": "initial",
    "head_ref": "",
    "prev_ref": "",
    "summary": "Initial implementation"
  },
  "rework_history": [
    {
      "version": "v1",
      "rework_id": "initial",
      "sha": "abc123456",
      "summary": "Initial implementation",
      "nodes": ["node_id_1"]
    }
  ],
  "nodes": [],
  "edges": [],
  "prd_items": [],
  "pre_deploy_alerts": [],
  "muted_files": []
}
```

### `nodes[]`
`id`, `layer` (0-based int), `name`, `role`, `state` (`untouched` | `guard` | `removed` | `modified` | `ddl` | `added`), `files[]`, plus optional `is_new` (bool for `ddl` nodes), `delta`, `summary`, `line_hint`, `repo` / `repos[]`, `prds[]`, `contract`, `schema_delta[]` (`{op: "+"|"-"|"~", col, note}`).

### `edges[]`
`from`, `to`, `state` (`untouched` | `removed` | `modified` | `added`), plus optional `risk` (bool, keep <= 3), `label`, `prds[]`.

### `prd_items[]`
`id`, `label`, `status` (`pass` | `warn` | `gap`), `requirement`, `actual`, `verify`, optional `nodes[]` (auto keyword-matched when omitted).

### `pre_deploy_alerts[]` & `muted_files[]`
- `pre_deploy_alerts[]`: `{"level": "ddl" | "order" | "backfill" | "verify" | "alert", "text": "..."}`
- `muted_files[]`: `{"group": "Lockfiles / Generated", "files": ["app:go.sum"]}`
