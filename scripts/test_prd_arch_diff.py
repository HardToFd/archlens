#!/usr/bin/env python3
"""Standalone open-source unit tests for prd-arch-diff extractor and renderer."""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import extract_diff_summary as extractor
import render_arch_diff as renderer


class PrdArchDiffOssTests(unittest.TestCase):
    def test_parse_repo_arg_windows_and_posix(self) -> None:
        self.assertEqual(
            extractor.parse_repo_arg(r"order-api=D:\work\repo::abc..def"),
            ("order-api", r"D:\work\repo", "abc..def"),
        )
        self.assertEqual(
            extractor.parse_repo_arg(r"order-api=D:\work\repo:abc..def"),
            ("order-api", r"D:\work\repo", "abc..def"),
        )

    def test_classify_file_categories_oss_defaults(self) -> None:
        self.assertEqual(extractor.classify_file("sql/ods/ods_table.sql", "M"), "ddl")
        self.assertEqual(extractor.classify_file("package-lock.json", "M"), "boilerplate")
        self.assertEqual(extractor.classify_file("Cargo.lock", "M"), "boilerplate")
        self.assertEqual(extractor.classify_file("internal/foo/bar.go", "D"), "deleted")
        self.assertEqual(extractor.classify_file("internal/foo/new.go", "A"), "added")
        self.assertEqual(extractor.classify_file("internal/foo/old.go", "M"), "modified")

    def test_reconcile_coverage_pass_and_uncovered_detection(self) -> None:
        diff_summary = {
            "totals": {"repos": 1, "files": 3, "insertions": 120, "deletions": 10},
            "repos": [
                {
                    "name": "app",
                    "mr_url": "https://gitlab.example.com/team/app/-/merge_requests/42",
                    "files": [
                        {"repo": "app", "path": "src/service.py", "added": 80, "deleted": 10, "category": "modified"},
                        {"repo": "app", "path": "src/old.py", "added": 0, "deleted": 0, "category": "deleted"},
                        {"repo": "app", "path": "go.sum", "added": 40, "deleted": 0, "category": "boilerplate"},
                    ],
                }
            ],
        }
        spec_ok = {
            "prd_id": "PRD-TEST",
            "title": "Test Arch Diff",
            "layout": "layered",
            "nodes": [
                {"id": "svc", "layer": 0, "name": "Service", "role": "Core", "state": "modified", "files": ["app:src/service.py"]},
                {"id": "old", "layer": 0, "name": "OldConsumer", "role": "Legacy", "state": "removed", "files": ["app:src/old.py"]},
            ],
            "edges": [{"from": "old", "to": "svc", "state": "removed", "label": "已下线"}],
            "muted_files": [{"group": "Lockfiles", "files": ["app:go.sum"]}],
            "prd_items": [{"id": "p1", "label": "需求1", "status": "pass", "requirement": "R", "actual": "A", "verify": "V"}],
            "pre_deploy_alerts": [{"level": "ddl", "text": "先执行 DDL"}],
        }
        cov_ok = renderer.reconcile_coverage(spec_ok, diff_summary, {})
        self.assertTrue(cov_ok["ok"])
        self.assertEqual(cov_ok["covered_files"], 3)
        self.assertEqual(cov_ok["uncovered"], [])

        expected_sha = hashlib.sha1(b"src/service.py").hexdigest()
        svc_files = cov_ok["enriched_node_files"]["svc"]
        self.assertEqual(
            svc_files[0]["gitlab_url"],
            f"https://gitlab.example.com/team/app/-/merge_requests/42/diffs#{expected_sha}",
        )

        html_out = renderer.render_html(spec_ok, cov_ok)
        self.assertNotIn("https://www.gstatic.com", html_out)
        self.assertIn("diff-rem", html_out)
        self.assertIn("文件覆盖 3/3 ✓", html_out)
        self.assertIn("先执行 DDL", html_out)
        self.assertIn(expected_sha, html_out)

        spec_missing = dict(spec_ok, muted_files=[])
        cov_bad = renderer.reconcile_coverage(spec_missing, diff_summary, {})
        self.assertFalse(cov_bad["ok"])
        self.assertEqual(len(cov_bad["uncovered"]), 1)
        self.assertEqual(cov_bad["uncovered"][0]["path"], "go.sum")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            spec_p = td_path / "spec.json"
            diff_p = td_path / "diff.json"
            out_p = td_path / "out.html"
            spec_p.write_text(json.dumps(spec_missing), encoding="utf-8")
            diff_p.write_text(json.dumps(diff_summary), encoding="utf-8")
            rc = renderer.main(["--spec", str(spec_p), "--diff-summary", str(diff_p), "--strict-coverage", "-o", str(out_p)])
            self.assertEqual(rc, 2)

    def test_pipeline_layout_and_mr_handoff_markdown(self) -> None:
        spec = {
            "prd_id": "PRD-PIPE",
            "title": "Pipeline Test",
            "layout": "pipeline",
            "animation_mode": "migration",
            "layer_headers": ["0. Source", "1. Stream", "2. Sink"],
            "nodes": [
                {"id": "src", "layer": 0, "name": "ApiPoller", "role": "Source", "state": "modified", "files": ["cli:a.go"]},
                {"id": "old", "layer": 1, "name": "OldConsumer", "role": "Legacy", "state": "removed", "files": ["cli:old.go"]},
                {"id": "mid", "layer": 1, "name": "FlinkJob", "role": "Stream", "state": "added", "files": ["cli:b.go"]},
                {"id": "dst", "layer": 2, "name": "WarehouseTable", "role": "Sink", "state": "ddl", "files": ["dw:c.sql"]},
            ],
            "edges": [
                {"from": "src", "to": "old", "state": "removed", "label": "Sunset"},
                {"from": "src", "to": "mid", "state": "added", "label": "app_id"},
                {"from": "mid", "to": "dst", "state": "added", "risk": True, "label": "Run ALTER first"},
            ],
            "prd_items": [{"id": "r1", "label": "Add field", "status": "warn", "requirement": "R1", "actual": "A1", "verify": "NOT_RUN"}],
        }
        cov = renderer.reconcile_coverage(spec, None, {})
        html_out = renderer.render_html(spec, cov)
        self.assertIn("pipeline auto-layout", html_out)
        self.assertIn('data-anim="migration"', html_out)
        self.assertIn("diff-cutover", html_out)
        self.assertIn("1. Stream", html_out)
        md = renderer.render_mr_handoff_markdown(spec, cov)
        self.assertIn("PRD-PIPE", md)
        self.assertIn("Run ALTER first", md)

    def test_rework_versioning_history_and_delta_badge(self) -> None:
        diff_summary = {
            "totals": {"repos": 1, "files": 2, "insertions": 50, "deletions": 5},
            "repos": [
                {
                    "name": "app",
                    "head_sha": "be3e2642e",
                    "prev_sha": "687f24c24",
                    "files": [
                        {"repo": "app", "path": "src/a.py", "added": 30, "deleted": 0, "category": "added", "in_latest_rework": False},
                        {"repo": "app", "path": "src/b.py", "added": 20, "deleted": 5, "category": "modified", "in_latest_rework": True},
                    ],
                }
            ],
        }
        spec = {
            "prd_id": "PRD-RW",
            "title": "Rework Test",
            "layout": "layered",
            "revision": {"version": "v3", "rework_id": "RW-002", "summary": "Fix null edge case"},
            "rework_history": [
                {"version": "v1", "rework_id": "initial", "sha": "111111111", "summary": "Initial impl", "nodes": ["n1"]},
                {"version": "v2", "rework_id": "RW-001", "sha": "687f24c24", "summary": "Round 1 review", "nodes": ["n2"]},
                {"version": "v3", "rework_id": "RW-002", "sha": "be3e2642e", "summary": "Fix null edge case", "nodes": ["n2"]},
            ],
            "nodes": [
                {"id": "n1", "layer": 0, "name": "NodeA", "role": "New", "state": "added", "files": ["app:src/a.py"]},
                {"id": "n2", "layer": 1, "name": "NodeB", "role": "Mod", "state": "modified", "files": ["app:src/b.py"]},
            ],
            "edges": [{"from": "n1", "to": "n2", "state": "added"}],
            "prd_items": [],
        }
        cov = renderer.reconcile_coverage(spec, diff_summary, {})
        rev = renderer.resolve_revision(spec, cov)
        self.assertEqual(rev["label"], "v3 · RW-002")
        html_out = renderer.render_html(spec, cov, revision=rev)
        self.assertIn("[v3 · RW-002]", html_out)
        self.assertIn("v2 (RW-001)", html_out)
        self.assertIn('class="rw-tag"', html_out)

    def test_lineage_mode_and_schema_delta_contract(self) -> None:
        spec = {
            "prd_id": "DW-TEST",
            "title": "Warehouse Lineage",
            "layout": "pipeline",
            "animation_mode": "lineage",
            "layer_headers": ["0. DWD", "1. DWS"],
            "nodes": [
                {
                    "id": "dwd",
                    "layer": 0,
                    "name": "dwd_order_wide",
                    "role": "DWD · DupKey",
                    "state": "ddl",
                    "contract": "DUPLICATE KEY(event_at) · DAY partition",
                    "schema_delta": [{"op": "+", "col": "first_create_at", "note": "added"}],
                    "files": [],
                },
                {
                    "id": "dws",
                    "layer": 1,
                    "name": "dws_order_hourly",
                    "role": "DWS · Rollup",
                    "state": "modified",
                    "schema_delta": [{"op": "-", "col": "legacy_tier", "note": "removed"}],
                    "files": [],
                },
            ],
            "edges": [{"from": "dwd", "to": "dws", "state": "modified", "risk": True, "label": "Idempotent key"}],
            "prd_items": [],
        }
        cov = renderer.reconcile_coverage(spec, None, {})
        html_out = renderer.render_html(spec, cov)
        self.assertIn('data-anim="lineage"', html_out)
        self.assertIn("first_create_at", html_out)
        self.assertIn("DUPLICATE KEY(event_at)", html_out)

    def test_no_dangling_edge_and_pixel_text_fit(self) -> None:
        spec = {
            "prd_id": "BRIDGE-TEST",
            "title": "Bridge Edge & Text Fit",
            "layout": "pipeline",
            "animation_mode": "migration",
            "nodes": [
                {"id": "new_cli", "layer": 0, "name": "worker_task_sync_very_long_identifier_name", "role": "Go CLI", "state": "added", "files": []},
                {"id": "old_go", "layer": 1, "name": "queue_asset_sync_daemon", "role": "Legacy Daemon", "state": "removed", "files": []},
            ],
            "edges": [{"from": "new_cli", "to": "old_go", "state": "removed", "label": "Cut legacy"}],
            "prd_items": [],
        }
        cov = renderer.reconcile_coverage(spec, None, {})
        html_out = renderer.render_html(spec, cov)
        self.assertIn("only-bridge", html_out)
        self.assertIn("queue_asset_sync_daemon</text>", html_out)
        self.assertLessEqual(
            renderer.estimate_text_px(
                renderer.fit_svg_text("worker_task_sync_very_long_identifier_name", 212.0, 14.5, mono=True),
                14.5,
                mono=True,
            ),
            212.0 + 14.5,
        )

    def test_repo_badges_and_multi_repo_filter(self) -> None:
        diff_summary = {
            "totals": {"repos": 2, "files": 2, "insertions": 10, "deletions": 2},
            "repos": [
                {"name": "billing-cli", "head_sha": "fb93f0a36", "files": [{"repo": "billing-cli", "path": "asset.go", "added": 8, "deleted": 0, "category": "added"}]},
                {"name": "core-api", "head_sha": "a08cd78b2", "files": [{"repo": "core-api", "path": "old.go", "added": 2, "deleted": 2, "category": "modified"}]},
            ],
        }
        spec = {
            "prd_id": "MULTI-REPO",
            "title": "Multi-Repo Badges",
            "layout": "pipeline",
            "nodes": [
                {"id": "n1", "layer": 0, "name": "cli_task", "role": "CLI", "state": "added", "files": ["billing-cli:asset.go"]},
                {"id": "n2", "layer": 1, "name": "daemon", "role": "Daemon", "state": "modified", "files": ["core-api:old.go"]},
            ],
            "edges": [{"from": "n1", "to": "n2", "state": "added"}],
            "prd_items": [],
        }
        cov = renderer.reconcile_coverage(spec, diff_summary, {})
        html_out = renderer.render_html(spec, cov)
        self.assertIn('data-repo="billing-cli"', html_out)
        self.assertIn('data-repo="core-api"', html_out)

    def test_remote_to_web_url_and_dual_host_anchors(self) -> None:
        self.assertEqual(
            extractor.remote_to_web_url("git@gitlab.example.com:platform/data-worker.git"),
            "https://gitlab.example.com/platform/data-worker",
        )
        self.assertEqual(
            extractor.remote_to_web_url("git@github.com:acme/order-service.git"),
            "https://github.com/acme/order-service",
        )
        gh_url = extractor.build_compare_file_url(
            "https://github.com/acme/order-service", "aaa111", "bbb222", "src/order.ts"
        )
        expected_sha256 = hashlib.sha256(b"src/order.ts").hexdigest()
        self.assertEqual(
            gh_url,
            f"https://github.com/acme/order-service/compare/aaa111...bbb222#diff-{expected_sha256}",
        )
        gh_pr = extractor.build_review_file_url(
            "https://github.com/acme/order-service/pull/88", "src/order.ts"
        )
        self.assertEqual(
            gh_pr,
            f"https://github.com/acme/order-service/pull/88/files#diff-{expected_sha256}",
        )
        gl_url = extractor.build_compare_file_url(
            "https://gitlab.example.com/team/repo", "aaa111", "bbb222", "sql/a.sql"
        )
        self.assertIn("/compare/aaa111...bbb222#", gl_url)

    def test_pipeline_zero_card_crossing_prd_fallback_and_new_ddl_visibility(self) -> None:
        spec = {
            "prd_id": "PRD-GEOM",
            "title": "Zero-Crossing Topology Regression",
            "layout": "pipeline",
            "animation_mode": "standard",
            "layer_headers": ["0. Source", "1. CLI", "2. Service", "3. MQ", "4. ODS"],
            "nodes": [
                {"id": "api", "layer": 0, "name": "External API", "role": "HTTP", "state": "untouched", "files": []},
                {"id": "auth", "layer": 0, "name": "Auth + Redis", "role": "Token", "state": "untouched", "files": []},
                {"id": "cli", "layer": 1, "name": "report_runner CLI", "role": "CLI", "state": "modified", "files": ["cli:run.go"]},
                {"id": "guard", "layer": 1, "name": "Existing Daily Jobs", "role": "Guard", "state": "guard", "files": []},
                {"id": "svc", "layer": 2, "name": "Hourly Collector Service", "role": "Collector", "state": "added", "files": ["cli:hourly.go"]},
                {"id": "reg", "layer": 2, "name": "Topic Registry", "role": "Topic", "state": "modified", "files": ["cli:init.go"]},
                {"id": "mq", "layer": 3, "name": "Kafka Hourly Topics", "role": "Topic", "state": "added", "files": []},
                {"id": "flink", "layer": 3, "name": "Flink Stream Job", "role": "Flink", "state": "added", "files": []},
                {"id": "ods1", "layer": 4, "name": "ods_campaign_metrics_hourly", "role": "29 cols", "state": "ddl", "files": ["dw:ods1.sql"]},
                {"id": "ods2", "layer": 4, "name": "ods_ad_group_metrics_hourly", "role": "31 cols", "state": "ddl", "files": ["dw:ods2.sql"]},
            ],
            "edges": [
                {"from": "api", "to": "svc", "state": "added", "risk": True, "label": "429 backoff"},
                {"from": "auth", "to": "svc", "state": "untouched"},
                {"from": "cli", "to": "svc", "state": "added"},
                {"from": "cli", "to": "guard", "state": "untouched"},
                {"from": "reg", "to": "svc", "state": "modified"},
                {"from": "svc", "to": "mq", "state": "added"},
                {"from": "mq", "to": "flink", "state": "added"},
                {"from": "flink", "to": "ods1", "state": "added", "risk": True, "label": "Create DDL first"},
                {"from": "flink", "to": "ods2", "state": "added", "risk": True, "label": "Separate grain"},
            ],
            "prd_items": [
                {"id": "AC-1", "label": "Hourly Collector", "status": "pass", "requirement": "hourly.go 429 backoff", "actual": "done", "verify": "ok"},
                {"id": "AC-2", "label": "Dual DDL", "status": "pass", "requirement": "ods_campaign_metrics_hourly DDL", "actual": "done", "verify": "ok"},
            ],
        }
        diff_summary = {
            "totals": {"repos": 2, "files": 5, "insertions": 100, "deletions": 2},
            "repos": [
                {
                    "name": "cli",
                    "files": [
                        {"repo": "cli", "path": "run.go", "git_status": "M", "added": 5, "deleted": 1, "category": "modified"},
                        {"repo": "cli", "path": "hourly.go", "git_status": "A", "added": 50, "deleted": 0, "category": "added"},
                        {"repo": "cli", "path": "init.go", "git_status": "M", "added": 5, "deleted": 1, "category": "modified"},
                    ],
                },
                {
                    "name": "dw",
                    "files": [
                        {"repo": "dw", "path": "ods1.sql", "git_status": "A", "added": 20, "deleted": 0, "category": "ddl"},
                        {"repo": "dw", "path": "ods2.sql", "git_status": "A", "added": 20, "deleted": 0, "category": "ddl"},
                    ],
                },
            ],
        }
        cov = renderer.reconcile_coverage(spec, diff_summary, {})
        boxes, _w, _h, mode = renderer.compute_layout(spec)
        geoms, _eb = renderer.build_edge_geometry(spec["edges"], boxes, mode)
        endpoints = []
        for g in geoms:
            pts = [(float(a), float(b)) for a, b in re.findall(r"[ML]\s*([\d.]+)\s+([\d.]+)", g["d"])]
            endpoints.append((round(pts[-1][0], 1), round(pts[-1][1], 1)))
            for i in range(len(pts) - 1):
                x1, y1 = pts[i]
                x2, y2 = pts[i + 1]
                for nid, b in boxes.items():
                    nx1, ny1, nx2, ny2 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]
                    if abs(y1 - y2) < 0.2 and ny1 + 1 < y1 < ny2 - 1:
                        self.assertFalse(max(x1, x2) > nx1 + 1 and min(x1, x2) < nx2 - 1, f"H-seg crosses {nid}")
                    if abs(x1 - x2) < 0.2 and nx1 + 1 < x1 < nx2 - 1:
                        self.assertFalse(max(y1, y2) > ny1 + 1 and min(y1, y2) < ny2 - 1, f"V-seg crosses {nid}")
        self.assertEqual(len(endpoints), len(set(endpoints)))
        html_out = renderer.render_html(spec, cov)
        self.assertIn('data-prds="AC-1"', html_out)
        self.assertIn('data-prds="AC-2"', html_out)
        self.assertIn("only-after node-ddl", html_out)

    def test_external_config_and_dependency_edge_hints(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            (td_path / ".archdiff.json").write_text(
                json.dumps({"host": "github", "boilerplate_patterns": [r"\.snap$"]}),
                encoding="utf-8",
            )
            cfg = extractor.load_archdiff_config(str(td_path))
            self.assertEqual(cfg.get("host"), "github")
            custom_bp = extractor.resolve_boilerplate_patterns(
                profile="oss", extra_patterns=cfg.get("boilerplate_patterns") or ()
            )
            self.assertEqual(extractor.classify_file("ui/button.test.snap", "A", boilerplate_patterns=custom_bp), "boilerplate")

            (td_path / "service.py").write_text("from billing_repo import charge\n", encoding="utf-8")
            (td_path / "billing_repo.py").write_text("def charge():\n    return True\n", encoding="utf-8")
            (td_path / "dwd_orders.sql").write_text("CREATE TABLE dwd_orders (id BIGINT);\n", encoding="utf-8")
            (td_path / "dws_orders.sql").write_text("SELECT * FROM dwd_orders;\n", encoding="utf-8")

            repos_out = [
                {
                    "name": "app",
                    "repo_path": str(td_path),
                    "files": [
                        {"repo": "app", "path": "service.py", "git_status": "M", "category": "modified", "symbols": []},
                        {"repo": "app", "path": "billing_repo.py", "git_status": "M", "category": "modified", "symbols": []},
                        {"repo": "app", "path": "dwd_orders.sql", "git_status": "A", "category": "ddl", "symbols": ["dwd_orders"]},
                        {"repo": "app", "path": "dws_orders.sql", "git_status": "M", "category": "ddl", "symbols": ["dws_orders"]},
                    ],
                }
            ]
            hints = extractor.extract_dependency_hints(repos_out)
            pairs = {(h["from"], h["to"], h["kind"]) for h in hints}
            self.assertIn(("app:service.py", "app:billing_repo.py", "import"), pairs)
            self.assertIn(("app:dwd_orders.sql", "app:dws_orders.sql", "sql_ref"), pairs)

            diff_summary = {"totals": {"repos": 1, "files": 4, "insertions": 10, "deletions": 0}, "repos": repos_out, "edge_hints": hints}
            spec = {
                "prd_id": "HINTS-1",
                "title": "Unmapped Dependency Hints",
                "layout": "layered",
                "nodes": [
                    {"id": "svc", "layer": 0, "name": "Service", "role": "Py", "state": "modified", "files": ["app:service.py"]},
                    {"id": "repo", "layer": 1, "name": "BillingRepo", "role": "Py", "state": "modified", "files": ["app:billing_repo.py"]},
                    {"id": "dwd", "layer": 1, "name": "dwd_orders", "role": "DWD", "state": "ddl", "files": ["app:dwd_orders.sql"]},
                    {"id": "dws", "layer": 2, "name": "dws_orders", "role": "DWS", "state": "ddl", "files": ["app:dws_orders.sql"]},
                ],
                "edges": [{"from": "dwd", "to": "dws", "state": "modified"}],
                "prd_items": [],
            }
            cov = renderer.reconcile_coverage(spec, diff_summary, {})
            self.assertEqual(cov["edge_hints_total"], 2)
            self.assertEqual(len(cov["unmapped_edge_hints"]), 1)
            md = renderer.render_mr_handoff_markdown(spec, cov)
            self.assertIn("`svc` → `repo`", md)

    def test_rust_ts_exports_cross_crate_hints_and_monorepo_boilerplate(self) -> None:
        oss_bp = extractor.resolve_boilerplate_patterns(profile="oss")
        self.assertEqual(extractor.classify_file("MODULE.bazel.lock", "M", boilerplate_patterns=oss_bp), "boilerplate")
        self.assertEqual(extractor.classify_file("schema/exports.json.zst", "M", boilerplate_patterns=oss_bp), "boilerplate")
        self.assertEqual(extractor.classify_file("tests/ui.snap", "M", boilerplate_patterns=oss_bp), "boilerplate")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            (td_path / "experimental_feature.rs").write_text("pub enum ExperimentalFeatureState {}\n", encoding="utf-8")
            (td_path / "catalog_processor.rs").write_text(
                "use my_protocol::{ExperimentalFeatureState, Config as ApiConfig};\n", encoding="utf-8"
            )
            (td_path / "other_config.rs").write_text("pub struct Config;\n", encoding="utf-8")
            (td_path / "ExperimentalFeatureState.ts").write_text("export type ExperimentalFeatureState = string;\n", encoding="utf-8")
            (td_path / "index.ts").write_text('export type { ExperimentalFeatureState } from "./ExperimentalFeatureState";\n', encoding="utf-8")

            repos_out = [
                {
                    "name": "monorepo",
                    "repo_path": str(td_path),
                    "files": [
                        {"repo": "monorepo", "path": "experimental_feature.rs", "git_status": "M", "category": "modified", "symbols": ["ExperimentalFeatureState"]},
                        {"repo": "monorepo", "path": "catalog_processor.rs", "git_status": "M", "category": "modified", "symbols": ["CatalogRequestProcessor"]},
                        {"repo": "monorepo", "path": "other_config.rs", "git_status": "M", "category": "modified", "symbols": ["Config"]},
                        {"repo": "monorepo", "path": "ExperimentalFeatureState.ts", "git_status": "A", "category": "added", "symbols": ["ExperimentalFeatureState"]},
                        {"repo": "monorepo", "path": "index.ts", "git_status": "M", "category": "modified", "symbols": []},
                    ],
                }
            ]
            hints = extractor.extract_dependency_hints(repos_out)
            pairs = {(h["from"], h["to"]) for h in hints}
            self.assertIn(("monorepo:catalog_processor.rs", "monorepo:experimental_feature.rs"), pairs)
            self.assertIn(("monorepo:index.ts", "monorepo:ExperimentalFeatureState.ts"), pairs)
            self.assertNotIn(("monorepo:catalog_processor.rs", "monorepo:other_config.rs"), pairs)

    def test_deep_monorepo_go_pkg_ts_paths_and_layered_zero_crossing(self) -> None:
        oss_bp = extractor.resolve_boilerplate_patterns(profile="oss")
        self.assertEqual(extractor.classify_file("packages/ui/types.gen.ts", "M", boilerplate_patterns=oss_bp), "boilerplate")
        self.assertEqual(extractor.classify_file("pkg/flags/toggles_gen.go", "M", boilerplate_patterns=oss_bp), "boilerplate")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            for rel, body in [
                ("pkg/services/ngalert/api/errors.go", "package api\n"),
                ("pkg/services/ngalert/api/handler.go", 'package api\nimport (\n\t"errors"\n\t"testing"\n\t"k8s.io/apimachinery/pkg/api/errors"\n\t"github.com/acme/demo/pkg/services/ngalert/prom/groupwriter"\n)\n'),
                ("pkg/services/ngalert/prom/groupwriter/writer.go", "package groupwriter\n"),
                ("public/app/routes/routes.tsx", 'import { x } from "app/features/alerting/routes";\nimport { y } from "app/features/plugins/routes";\n'),
                ("public/app/features/plugins/routes.tsx", "export const y = 1;\n"),
            ]:
                p = td_path / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")

            repos_out = [
                {
                    "name": "mono",
                    "repo_path": str(td_path),
                    "files": [
                        {"repo": "mono", "path": "pkg/services/ngalert/api/errors.go", "git_status": "M", "category": "modified", "symbols": []},
                        {"repo": "mono", "path": "pkg/services/ngalert/api/handler.go", "git_status": "M", "category": "modified", "symbols": []},
                        {"repo": "mono", "path": "pkg/services/ngalert/prom/groupwriter/writer.go", "git_status": "A", "category": "added", "symbols": []},
                        {"repo": "mono", "path": "public/app/routes/routes.tsx", "git_status": "M", "category": "modified", "symbols": []},
                        {"repo": "mono", "path": "public/app/features/plugins/routes.tsx", "git_status": "M", "category": "modified", "symbols": []},
                    ],
                }
            ]
            hints = extractor.extract_dependency_hints(repos_out)
            pairs = {(h["from"], h["to"]) for h in hints}
            self.assertIn(("mono:pkg/services/ngalert/api/handler.go", "mono:pkg/services/ngalert/prom/groupwriter/writer.go"), pairs)
            self.assertNotIn(("mono:pkg/services/ngalert/api/handler.go", "mono:pkg/services/ngalert/api/errors.go"), pairs)
            ts_evidences = [h["evidence"] for h in hints if h["from"].endswith("app/routes/routes.tsx")]
            self.assertEqual(ts_evidences, ["app/features/plugins/routes"])

        spec = {
            "prd_id": "LAYERED-SKIP",
            "title": "Layered Skip & Feedback Zero-Crossing",
            "layout": "layered",
            "nodes": [
                {"id": "n0", "layer": 0, "name": "Entry", "role": "L0", "state": "modified", "files": []},
                {"id": "n1a", "layer": 1, "name": "API", "role": "L1", "state": "modified", "files": []},
                {"id": "n1b", "layer": 1, "name": "Flags", "role": "L1", "state": "modified", "files": []},
                {"id": "n2", "layer": 2, "name": "Writer", "role": "L2", "state": "added", "files": []},
                {"id": "n3", "layer": 3, "name": "Store", "role": "L3", "state": "modified", "files": []},
            ],
            "edges": [
                {"from": "n0", "to": "n1a", "state": "modified"},
                {"from": "n0", "to": "n3", "state": "added", "label": "Skip 3 layers"},
                {"from": "n1a", "to": "n3", "state": "modified", "label": "Skip 2 layers"},
                {"from": "n3", "to": "n1b", "state": "modified", "label": "Upward feedback"},
            ],
            "prd_items": [],
        }
        boxes, _w, _h, mode = renderer.compute_layout(spec)
        geoms, _ = renderer.build_edge_geometry(spec["edges"], boxes, mode)
        for g in geoms:
            pts = [(float(a), float(b)) for a, b in re.findall(r"[ML]\s*([\d.]+)\s+([\d.]+)", g["d"])]
            for i in range(len(pts) - 1):
                x1, y1 = pts[i]
                x2, y2 = pts[i + 1]
                for nid, b in boxes.items():
                    nx1, ny1, nx2, ny2 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]
                    if abs(y1 - y2) < 0.2 and ny1 + 1 < y1 < ny2 - 1:
                        self.assertFalse(max(x1, x2) > nx1 + 1 and min(x1, x2) < nx2 - 1, f"H-seg crosses {nid}")
                    if abs(x1 - x2) < 0.2 and nx1 + 1 < x1 < nx2 - 1:
                        self.assertFalse(max(y1, y2) > ny1 + 1 and min(y1, y2) < ny2 - 1, f"V-seg crosses {nid}")

    def test_six_tier_svg_layer_hierarchy_and_swimlane_controls(self) -> None:
        spec = {
            "prd_id": "LAYER-ZORDER",
            "title": "6-Tier SVG Layer Hierarchy",
            "layout": "layered",
            "layer_headers": ["0. Gateway", "1. Core Service", "2. Storage"],
            "nodes": [
                {"id": "entry", "layer": 0, "name": "Gateway", "role": "Anchor", "state": "untouched", "files": []},
                {"id": "svc", "layer": 1, "name": "OrderSvc", "role": "Core", "state": "modified", "files": []},
                {"id": "db", "layer": 2, "name": "OrdersDB", "role": "DDL", "state": "ddl", "files": []},
            ],
            "edges": [
                {"from": "entry", "to": "svc", "state": "modified", "label": "Standard call"},
                {"from": "svc", "to": "db", "state": "modified", "risk": True, "label": "Run DDL first"},
            ],
            "prd_items": [],
        }
        cov = renderer.reconcile_coverage(spec, None, {})
        html_out = renderer.render_html(spec, cov)
        layer_ids = [
            'id="layer-bands"',
            'id="layer-edges-base"',
            'id="layer-edges-risk"',
            'id="layer-nodes-anchor"',
            'id="layer-nodes-active"',
            'id="layer-annotations"',
        ]
        positions = [html_out.index(lid) for lid in layer_ids]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('data-from="svc" data-to="db"', html_out[positions[2] : positions[3]])
        self.assertIn('data-node="entry"', html_out[positions[3] : positions[4]])
        self.assertIn('data-node="svc"', html_out[positions[4] : positions[5]])
        self.assertIn("0. Gateway", html_out)
        self.assertIn('data-layer-toggle="edges-base"', html_out)
        self.assertIn("focusNodeNeighborhood", html_out)

    def test_same_layer_label_gap_and_zero_visual_overlaps(self) -> None:
        spec = {
            "prd_id": "VISUAL-5-INV",
            "title": "Same-Layer Label Gap & Left Rail Isolation",
            "layout": "layered",
            "layer_headers": ["0. Bootstrap", "1. API & Feature Flags", "2. Writer Engine", "3. Persistence"],
            "nodes": [
                {"id": "boot", "layer": 0, "name": "ServiceBootstrap", "role": "Entry", "state": "modified", "files": []},
                {"id": "api", "layer": 1, "name": "ConvertPrometheus API", "role": "HTTP Routing", "state": "modified", "files": []},
                {"id": "flag", "layer": 1, "name": "featuremgmt Toggle Registry", "role": "Toggle Registry", "state": "modified", "files": []},
                {"id": "writer", "layer": 2, "name": "prom/groupwriter", "role": "Writer", "state": "added", "files": []},
                {"id": "store", "layer": 3, "name": "rules/legacy Service", "role": "Store", "state": "modified", "files": []},
            ],
            "edges": [
                {"from": "boot", "to": "api", "state": "modified", "label": "Wire API"},
                {"from": "boot", "to": "store", "state": "modified", "label": "Skip 3 layers"},
                {"from": "api", "to": "flag", "state": "modified", "label": "Check Toggle"},
                {"from": "api", "to": "writer", "state": "added", "risk": True, "label": "Rules API Write"},
                {"from": "writer", "to": "store", "state": "added", "label": "Persist"},
            ],
            "prd_items": [],
        }
        cov = renderer.reconcile_coverage(spec, None, {})
        html_out = renderer.render_html(spec, cov)
        self.assertIn("featuremgmt Toggle Registry</text>", html_out)

        node_rects = [
            (float(x), float(y), float(x) + float(w), float(y) + float(h))
            for x, y, w, h in re.findall(r'class="card-bg" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', html_out)
        ]
        hdr_rects = [
            (float(x), float(y), float(x) + float(w), float(y) + float(h))
            for x, y, w, h in re.findall(
                r'class="lane-header"[^>]*>(?:<title>.*?</title>)?<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"',
                html_out,
            )
        ]
        lbl_rects = [
            (float(x), float(y), float(x) + float(w), float(y) + float(h))
            for x, y, w, h in re.findall(
                r'class="edge-label[^"]*"><rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"',
                html_out,
            )
        ]
        self.assertEqual(len(lbl_rects), 5)

        def overlaps(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
            return a[0] < b[2] - 0.5 and a[2] > b[0] + 0.5 and a[1] < b[3] - 0.5 and a[3] > b[1] + 0.5

        for lr in lbl_rects:
            for nr in node_rects:
                self.assertFalse(overlaps(lr, nr), f"Label {lr} overlaps node {nr}")
            for hr in hdr_rects:
                self.assertFalse(overlaps(lr, hr), f"Label {lr} overlaps header {hr}")
        for i in range(len(lbl_rects)):
            for j in range(i + 1, len(lbl_rects)):
                self.assertFalse(overlaps(lbl_rects[i], lbl_rects[j]))

        for d in re.findall(r'class="arch-edge[^"]*" d="([^"]+)"', html_out):
            pts = [(float(a), float(b)) for a, b in re.findall(r"[ML]\s*([\d.]+)\s+([\d.]+)", d)]
            for i in range(len(pts) - 1):
                x1, y1 = pts[i]
                x2, y2 = pts[i + 1]
                for rect in node_rects + hdr_rects:
                    if abs(y1 - y2) < 0.2 and rect[1] + 1 < y1 < rect[3] - 1:
                        self.assertFalse(max(x1, x2) > rect[0] + 1 and min(x1, x2) < rect[2] - 1)
                    if abs(x1 - x2) < 0.2 and rect[0] + 1 < x1 < rect[2] - 1:
                        self.assertFalse(max(y1, y2) > rect[1] + 1 and min(y1, y2) < rect[3] - 1)

    def test_java_jvm_cross_package_same_package_and_scala_interop_hints(self) -> None:
        oss_bp = extractor.resolve_boilerplate_patterns(profile="oss")
        self.assertEqual(extractor.classify_file("gradle.lockfile", "M", boilerplate_patterns=oss_bp), "boilerplate")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            files_content = {
                "clients/src/main/java/org/acme/common/requests/HeartbeatRequest.java": (
                    "package org.acme.common.requests;\n"
                    "public class HeartbeatRequest { public static final int V3 = 3; }\n"
                ),
                "server/src/main/java/org/acme/server/LifecycleManager.java": (
                    "package org.acme.server;\n"
                    "import static org.acme.common.requests.HeartbeatRequest.V3;\n"
                    "public class LifecycleManager { int v = V3; }\n"
                ),
                "core/src/main/scala/org/acme/core/BrokerMain.scala": (
                    "package org.acme.core\n"
                    "import org.acme.server.LifecycleManager\n"
                    "class BrokerMain(m: LifecycleManager)\n"
                ),
                "streams/src/main/java/org/acme/streams/state/HeadersStoreAdapter.java": (
                    "package org.acme.streams.state;\n"
                    "public class HeadersStoreAdapter {}\n"
                ),
                "streams/src/main/java/org/acme/streams/state/HeadersStoreBuilder.java": (
                    "package org.acme.streams.state;\n"
                    "public class HeadersStoreBuilder { HeadersStoreAdapter build() { return new HeadersStoreAdapter(); } }\n"
                ),
                "streams/src/test/java/org/acme/streams/state/HeadersStoreAdapterTest.java": (
                    "package org.acme.streams.state;\n"
                    "public class HeadersStoreAdapterTest { HeadersStoreAdapter a = new HeadersStoreAdapter(); }\n"
                ),
            }
            entries = []
            for rel, body in files_content.items():
                p = td_path / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")
                entries.append({"repo": "jvm", "path": rel, "git_status": "M", "category": "modified", "symbols": []})

            hints = extractor.extract_dependency_hints([{"name": "jvm", "repo_path": str(td_path), "files": entries}])
            triples = {(h["from"].split("/")[-1], h["to"].split("/")[-1], h["kind"]) for h in hints}
            self.assertIn(("LifecycleManager.java", "HeartbeatRequest.java", "import"), triples)
            self.assertIn(("BrokerMain.scala", "LifecycleManager.java", "import"), triples)
            self.assertIn(("HeadersStoreBuilder.java", "HeadersStoreAdapter.java", "same_pkg_ref"), triples)
            self.assertIn(("HeadersStoreAdapterTest.java", "HeadersStoreAdapter.java", "same_pkg_ref"), triples)

    def test_polyglot_cpp_csharp_php_ruby_swift_dart_elixir_proto_lua_shell(self) -> None:
        oss_bp = extractor.resolve_boilerplate_patterns(profile="oss")
        for bp_file in (
            "Package.resolved", "Podfile.lock", "pubspec.lock", "mix.lock",
            "packages.lock.json", "lib/models/user.g.dart", "lib/models/user.freezed.dart",
            "Forms/MainForm.Designer.cs", "proto/order.pb.cc", "proto/order.pb.h",
        ):
            self.assertEqual(extractor.classify_file(bp_file, "M", boilerplate_patterns=oss_bp), "boilerplate", bp_file)

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            files_content = {
                "cpp/storage/page_cache.hpp": "class PageCache {};\n",
                "cpp/storage/engine.cpp": '#include <vector>\n#include "storage/page_cache.hpp"\n',
                "dotnet/Services/PaymentGateway.cs": "namespace Acme.Services;\npublic class PaymentGateway {}\n",
                "dotnet/Controllers/OrderController.cs": "using Acme.Services;\npublic class OrderController { PaymentGateway g; }\n",
                "php/app/Services/BillingService.php": "<?php\nnamespace App\\Services;\nclass BillingService {}\n",
                "php/app/Http/OrderController.php": "<?php\nuse App\\Services\\BillingService;\nclass OrderController {}\n",
                "ruby/lib/acme/rate_limiter.rb": "module Acme\n  class RateLimiter; end\nend\n",
                "ruby/lib/acme/api_client.rb": "require_relative 'rate_limiter'\nclass ApiClient; end\n",
                "swift/Sources/Core/SessionManager.swift": "public actor SessionManager {}\n",
                "swift/Sources/App/AuthFlow.swift": "import Core\nclass AuthFlow { let s: SessionManager }\n",
                "dart/lib/data/cart_repository.dart": "class CartRepository {}\n",
                "dart/lib/ui/cart_page.dart": "import 'package:shop/data/cart_repository.dart';\nclass CartPage {}\n",
                "elixir/lib/my_app/billing/invoice.ex": "defmodule MyApp.Billing.Invoice do\nend\n",
                "elixir/lib/my_app/web/checkout.ex": "defmodule MyApp.Web.Checkout do\n  alias MyApp.Billing.Invoice\nend\n",
                "proto/common/money.proto": "syntax = \"proto3\";\nmessage Money {}\n",
                "proto/orders/order.proto": 'import "common/money.proto";\nmessage Order {}\n',
                "lua/net/retry_policy.lua": "local M = {}\nreturn M\n",
                "lua/net/http_worker.lua": 'local r = require("net.retry_policy")\n',
                "scripts/lib/env_check.sh": "check_env() { :; }\n",
                "scripts/deploy.sh": "source ./lib/env_check.sh\n",
            }
            entries = []
            for rel, body in files_content.items():
                p = td_path / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")
                entries.append({"repo": "poly", "path": rel, "git_status": "M", "category": "modified", "symbols": []})

            hints = extractor.extract_dependency_hints([{"name": "poly", "repo_path": str(td_path), "files": entries}])
            pairs = {(h["from"].split("/")[-1], h["to"].split("/")[-1]) for h in hints}
            for expected in (
                ("engine.cpp", "page_cache.hpp"),
                ("OrderController.cs", "PaymentGateway.cs"),
                ("OrderController.php", "BillingService.php"),
                ("api_client.rb", "rate_limiter.rb"),
                ("AuthFlow.swift", "SessionManager.swift"),
                ("cart_page.dart", "cart_repository.dart"),
                ("checkout.ex", "invoice.ex"),
                ("order.proto", "money.proto"),
                ("http_worker.lua", "retry_policy.lua"),
                ("deploy.sh", "env_check.sh"),
            ):
                self.assertIn(expected, pairs, f"Missing polyglot hint: {expected} in {pairs}")

    def test_bilingual_i18n_en_zh_and_paired_lang_links(self) -> None:
        spec_en = {
            "prd_id": "PR-101",
            "title": "Add token bucket rate limiter",
            "layout": "layered",
            "nodes": [
                {"id": "api", "layer": 0, "name": "OrderHandler", "role": "HTTP Entry", "state": "modified", "files": ["app:api.go"]},
                {"id": "lim", "layer": 1, "name": "RateLimiter", "role": "Token Bucket", "state": "added", "files": ["app:limiter.go"]},
            ],
            "edges": [{"from": "api", "to": "lim", "state": "added", "risk": True, "label": "Enforce quota"}],
            "prd_items": [{"id": "AC-1", "label": "Quota check", "status": "pass", "requirement": "Limit QPS", "actual": "Added bucket", "verify": "go test PASS"}],
        }
        diff_summary = {
            "totals": {"repos": 1, "files": 2, "insertions": 45, "deletions": 3},
            "repos": [
                {
                    "name": "app",
                    "host": "github",
                    "files": [
                        {"repo": "app", "path": "api.go", "added": 15, "deleted": 3, "category": "modified"},
                        {"repo": "app", "path": "limiter.go", "added": 30, "deleted": 0, "category": "added"},
                    ],
                }
            ],
        }
        cov = renderer.reconcile_coverage(spec_en, diff_summary, {})
        self.assertEqual(renderer.detect_lang(spec_en, "auto"), "en")

        html_en = renderer.render_html(spec_en, cov, lang="auto", alt_lang_href="demo.zh.html", gallery_href="../index.html")
        self.assertIn('<html lang="en" data-theme="dark" data-lang="en">', html_en)
        self.assertIn("Coverage 2/2 ✓", html_en)
        self.assertIn("👁 Hold Before", html_en)
        self.assertIn("SVG Layers:", html_en)
        self.assertIn('href="demo.zh.html"', html_en)
        self.assertIn('href="../index.html"', html_en)

        md_en = renderer.render_mr_handoff_markdown(spec_en, cov, lang="en")
        self.assertIn("## Architecture Review Handoff", md_en)
        self.assertIn("### Focus Review Points on GitHub", md_en)
        self.assertIn("### PRD Verification Status", md_en)

        html_zh = renderer.render_html(spec_en, cov, lang="zh")
        self.assertIn('<html lang="zh-CN" data-theme="dark" data-lang="zh">', html_zh)
        self.assertIn("文件覆盖 2/2 ✓", html_zh)
        self.assertIn('id="btnLang"', html_zh)


if __name__ == "__main__":
    unittest.main()
