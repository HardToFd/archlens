#!/usr/bin/env python3
"""Render a compact arch-diff.json into a 100% offline, zero-CDN animated HTML architecture diff.

Key capabilities:
- Automatic SVG layout for both `layered` (top-to-bottom service architecture) and `pipeline`
  (left-to-right data flow) diagrams with clean channel-routed rounded orthogonal edges.
- Video-style Before -> Removed (red dashed) -> Modified/DDL (amber/red) -> Added (green) -> After
  animation loop plus Hold-to-Compare Before and keyboard controls.
- Deterministic 100% git-diff file coverage reconciliation against extract_diff_summary.py output.
- Minimal 2-line video-grade nodes, PRD status-dot spotlight pills, pre-deploy red-light strip,
  and direct GitLab MR diff SHA1 anchor links.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import sys
from pathlib import Path
from typing import Any


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


I18N: dict[str, dict[str, str]] = {
    "zh": {
        "html_lang": "zh-CN",
        "default_title": "架构级 Diff 演变图",
        "btn_hold_before": "👁 按住看改前",
        "btn_hold_before_title": "按住瞬间对照改动前结构",
        "btn_pause": "⏸ 暂停",
        "btn_play": "▶ 播放",
        "btn_lang_switch": "🌐 EN",
        "btn_lang_title": "切换为英文界面 / Switch to English",
        "gallery_label": "← 画廊",
        "gallery_title": "返回 18 语言交互式示例画廊",
        "prd_mapping": "PRD 映射：",
        "prd_all": "全貌",
        "rework_label": "返修：",
        "rework_all": "全量累计",
        "rework_current": " · 当前",
        "repo_label": "仓库：",
        "repo_all": "全仓",
        "legend_rem_ddl": "移除/DDL",
        "legend_mod_risk": "改既有/风险",
        "legend_add": "新增",
        "legend_untouched": "未动",
        "zoom_out_title": "缩小",
        "zoom_reset_title": "100% 原始清晰尺寸",
        "zoom_in_title": "放大",
        "zoom_fit": "适配",
        "zoom_fit_title": "适配屏幕宽度",
        "layer_label": "图层层级：",
        "l0_name": "泳道",
        "l0_title": "切换 L0 架构泳道底带与层级标尺",
        "l1_name": "普通边",
        "l1_title": "切换 L1 常规依赖边（大图去噪）",
        "l2_name": "风险边",
        "l2_title": "切换 L2 琥珀风险边",
        "l3_name": "锚定节点",
        "l3_title": "切换 L3 未动/护栏锚定节点",
        "l5_name": "边标签",
        "l5_title": "切换 L5 连线文字标签",
        "btn_clear_focus": "✕ 退出聚焦",
        "btn_clear_focus_title": "清除节点邻域或泳道层聚焦",
        "insp_default_title": "总览 · 零代码结构导览",
        "insp_default_desc": "点击图上任意节点看 1 句业务影响与 Diff 直跳链接；按住「看改前」或空格键可随时对照基线。",
        "cov_ok_fmt": "文件覆盖 {covered}/{total} ✓",
        "cov_err_fmt": "⚠ 漏覆盖 {uncovered}/{total} 文件",
        "cov_muted": "未传入 diff 索引（跳过覆盖校验）",
        "meta_files_fmt": "{total} 文件 · +{ins} / -{dels} 行",
        "pill_ddl_new": "+ 新建 DDL",
        "pill_ddl_mod": "DDL 变更",
        "pill_rem": "− 移除",
        "pill_add": "+ 新增",
        "pill_mod": "改造",
        "cov_drawer_uncovered": "⚠ 以下 git diff 文件未映射到任何节点或静音桶（请审查是否遗漏）：",
        "cov_drawer_ok_prefix": "✓ 确定性校验通过：git diff 全部 ",
        "cov_drawer_ok_suffix": " 个改动文件均已归属到图上节点或静音样板桶，无遗漏。",
        "cov_drawer_muted": "静音样板桶 · ",
        "focus_lane_title": "泳道层聚焦 · ",
        "focus_lane_tag_a": "本层 ",
        "focus_lane_tag_b": " 个节点 · 关联 ",
        "focus_lane_tag_c": " 个模块",
        "focus_lane_desc": "已高亮该架构层的全部模块及其直接上下游连线；再次点击该层标头或点击空白处恢复全貌。",
        "repo_filter_title": "仓库筛选 · ",
        "repo_filter_tag_a": "涉及 ",
        "repo_filter_tag_b": " 个模块节点",
        "repo_filter_desc_a": "高亮显示归属于仓库 ",
        "repo_filter_desc_b": " 的全部改动模块；点击「全仓」恢复全貌。",
        "rw_title": "返修版本 · ",
        "rw_tag_fallback": "返修记录",
        "prd_pass": "🟢 已对齐",
        "prd_warn": "🟡 需留意",
        "prd_gap": "🔴 缺口",
        "prd_item_title": "PRD 条目 · ",
        "prd_req_prefix": "要求：",
        "prd_actual_sep": "  →  实现：",
        "contract_prefix": "表契约 · ",
        "latest_rework_dot": "●本轮",
    },
    "en": {
        "html_lang": "en",
        "default_title": "Architecture Diff Diagram",
        "btn_hold_before": "👁 Hold Before",
        "btn_hold_before_title": "Hold to compare baseline architecture before changes",
        "btn_pause": "⏸ Pause",
        "btn_play": "▶ Play",
        "btn_lang_switch": "🌐 中文",
        "btn_lang_title": "Switch to Chinese / 切换为中文界面",
        "gallery_label": "← Gallery",
        "gallery_title": "Back to 18-Language Interactive Demo Gallery",
        "prd_mapping": "PRD Mapping:",
        "prd_all": "All",
        "rework_label": "Revisions:",
        "rework_all": "All Rounds",
        "rework_current": " · Current",
        "repo_label": "Repos:",
        "repo_all": "All Repos",
        "legend_rem_ddl": "Removed / DDL",
        "legend_mod_risk": "Modified / Risk",
        "legend_add": "Added",
        "legend_untouched": "Unchanged",
        "zoom_out_title": "Zoom out",
        "zoom_reset_title": "Reset to 100% crisp scale",
        "zoom_in_title": "Zoom in",
        "zoom_fit": "Fit",
        "zoom_fit_title": "Fit to viewport width",
        "layer_label": "SVG Layers:",
        "l0_name": "Bands",
        "l0_title": "Toggle L0 architecture swimlane bands & layer headers",
        "l1_name": "Base Edges",
        "l1_title": "Toggle L1 standard dependency edges (declutter large graphs)",
        "l2_name": "Risk Edges",
        "l2_title": "Toggle L2 elevated amber risk edges",
        "l3_name": "Anchors",
        "l3_title": "Toggle L3 unchanged & guard anchor nodes",
        "l5_name": "Labels",
        "l5_title": "Toggle L5 edge text annotations",
        "btn_clear_focus": "✕ Clear Focus",
        "btn_clear_focus_title": "Clear node neighborhood or swimlane spotlight",
        "insp_default_title": "Overview · Architecture Diff Guide",
        "insp_default_desc": "Click any node to inspect business impact & direct code diff anchors; hold 'Hold Before' or press Space to compare baseline.",
        "cov_ok_fmt": "Coverage {covered}/{total} ✓",
        "cov_err_fmt": "⚠ Uncovered {uncovered}/{total} files",
        "cov_muted": "No diff summary (coverage check skipped)",
        "meta_files_fmt": "{total} files · +{ins} / -{dels} lines",
        "pill_ddl_new": "+ New DDL",
        "pill_ddl_mod": "DDL Change",
        "pill_rem": "− Removed",
        "pill_add": "+ Added",
        "pill_mod": "Modified",
        "cov_drawer_uncovered": "⚠ Unmapped git diff files (not assigned to any node or muted bucket):",
        "cov_drawer_ok_prefix": "✓ Deterministic reconciliation passed: all ",
        "cov_drawer_ok_suffix": " changed git diff files are accounted for with zero omissions.",
        "cov_drawer_muted": "Muted Boilerplate · ",
        "focus_lane_title": "Layer Spotlight · ",
        "focus_lane_tag_a": "",
        "focus_lane_tag_b": " nodes in layer · ",
        "focus_lane_tag_c": " connected modules",
        "focus_lane_desc": "Highlighting all modules in this layer and their direct upstream/downstream edges. Click the header again or canvas whitespace to reset.",
        "repo_filter_title": "Repo Filter · ",
        "repo_filter_tag_a": "",
        "repo_filter_tag_b": " module nodes",
        "repo_filter_desc_a": "Highlighting all changed modules belonging to repository ",
        "repo_filter_desc_b": ". Click 'All Repos' to restore full view.",
        "rw_title": "Revision · ",
        "rw_tag_fallback": "Revision",
        "prd_pass": "🟢 Pass",
        "prd_warn": "🟡 Warn",
        "prd_gap": "🔴 Gap",
        "prd_item_title": "PRD Item · ",
        "prd_req_prefix": "Requirement: ",
        "prd_actual_sep": "  →  Implemented: ",
        "contract_prefix": "Contract · ",
        "latest_rework_dot": "●Latest",
    },
}


def detect_lang(spec: dict[str, Any], cli_lang: str = "auto") -> str:
    norm = (cli_lang or "auto").strip().lower()
    if norm in ("zh", "zh-cn", "cn"):
        return "zh"
    if norm in ("en", "en-us"):
        return "en"
    spec_lang = str(spec.get("lang") or "").strip().lower()
    if spec_lang in ("zh", "zh-cn", "cn"):
        return "zh"
    if spec_lang in ("en", "en-us"):
        return "en"
    sample = json.dumps(spec, ensure_ascii=False)
    for ch in sample:
        if "\u4e00" <= ch <= "\u9fff":
            return "zh"
    return "en"


def gitlab_diff_anchor(filepath: str) -> str:
    return hashlib.sha1(filepath.encode("utf-8")).hexdigest()


def github_diff_anchor(filepath: str) -> str:
    return "diff-" + hashlib.sha256(filepath.encode("utf-8")).hexdigest()


def detect_git_host(url: str) -> str:
    low = (url or "").strip().lower()
    if "github.com" in low or "/pull/" in low:
        return "github"
    return "gitlab"


def build_review_file_url(review_url: str, filepath: str) -> str:
    if not review_url:
        return ""
    base = review_url.rstrip("/")
    if detect_git_host(base) == "github":
        if not base.endswith("/files"):
            base = f"{base}/files"
        return f"{base}#{github_diff_anchor(filepath)}"
    if not base.endswith("/diffs"):
        base = f"{base}/diffs"
    return f"{base}#{gitlab_diff_anchor(filepath)}"


def build_gitlab_file_url(mr_url: str, filepath: str) -> str:
    return build_review_file_url(mr_url, filepath)


def normalize_file_ref(ref: str, default_repo: str = "") -> tuple[str, str]:
    ref = ref.strip().replace("\\", "/")
    if ":" in ref and not re_drive_letter(ref):
        repo, path = ref.split(":", 1)
        return repo.strip(), path.strip().lstrip("/")
    return default_repo, ref.lstrip("/")


def re_drive_letter(s: str) -> bool:
    return len(s) >= 2 and s[1] == ":" and s[0].isalpha()


def reconcile_coverage(
    spec: dict[str, Any],
    diff_summary: dict[str, Any] | None,
    cli_mr_urls: dict[str, str],
) -> dict[str, Any]:
    """Deterministically check whether every file in git diff is mapped to a node or muted_files."""
    mr_urls: dict[str, str] = {}
    if diff_summary:
        for repo in diff_summary.get("repos", []):
            if repo.get("mr_url"):
                mr_urls[repo["name"]] = repo["mr_url"]
    mr_urls.update(spec.get("mr_urls") or {})
    mr_urls.update(spec.get("pr_urls") or {})
    mr_urls.update(cli_mr_urls)

    default_repo = ""
    diff_index: dict[tuple[str, str], dict[str, Any]] = {}
    path_only_index: dict[str, list[tuple[str, str]]] = {}

    if diff_summary:
        repos = diff_summary.get("repos", [])
        if len(repos) == 1:
            default_repo = repos[0]["name"]
        for repo in repos:
            rname = repo["name"]
            for f in repo.get("files", []):
                key = (rname, f["path"].replace("\\", "/"))
                diff_index[key] = f
                path_only_index.setdefault(key[1], []).append(key)

    covered_keys: set[tuple[str, str]] = set()
    enriched_node_files: dict[str, list[dict[str, Any]]] = {}

    def resolve_ref(ref: str) -> tuple[str, str]:
        r, p = normalize_file_ref(ref, default_repo)
        if (r, p) in diff_index:
            return (r, p)
        if not r and p in path_only_index and len(path_only_index[p]) == 1:
            return path_only_index[p][0]
        return (r, p)

    for node in spec.get("nodes", []):
        nid = node["id"]
        flist: list[dict[str, Any]] = []
        for raw_ref in node.get("files", []):
            r, p = resolve_ref(raw_ref)
            if (r, p) in diff_index:
                covered_keys.add((r, p))
                meta = diff_index[(r, p)]
                flist.append(
                    {
                        "repo": r,
                        "path": p,
                        "added": meta.get("added", 0),
                        "deleted": meta.get("deleted", 0),
                        "git_status": meta.get("git_status", ""),
                        "category": meta.get("category", "modified"),
                        "in_latest_rework": bool(meta.get("in_latest_rework", False)),
                        "gitlab_url": build_review_file_url(mr_urls.get(r, ""), p)
                        or meta.get("diff_url", "")
                        or meta.get("gitlab_url", ""),
                    }
                )
            else:
                flist.append(
                    {
                        "repo": r,
                        "path": p,
                        "added": None,
                        "deleted": None,
                        "category": "ref",
                        "in_latest_rework": False,
                        "gitlab_url": build_gitlab_file_url(mr_urls.get(r, ""), p),
                    }
                )
        enriched_node_files[nid] = flist

    muted_groups_out: list[dict[str, Any]] = []
    for grp in spec.get("muted_files", []):
        gfiles: list[dict[str, Any]] = []
        for raw_ref in grp.get("files", []):
            r, p = resolve_ref(raw_ref)
            if (r, p) in diff_index:
                covered_keys.add((r, p))
                meta = diff_index[(r, p)]
                gfiles.append(
                    {
                        "repo": r,
                        "path": p,
                        "added": meta.get("added", 0),
                        "deleted": meta.get("deleted", 0),
                        "gitlab_url": build_review_file_url(mr_urls.get(r, ""), p)
                        or meta.get("diff_url", "")
                        or meta.get("gitlab_url", ""),
                    }
                )
            else:
                gfiles.append(
                    {
                        "repo": r,
                        "path": p,
                        "added": None,
                        "deleted": None,
                        "gitlab_url": build_gitlab_file_url(mr_urls.get(r, ""), p),
                    }
                )
        muted_groups_out.append({"group": grp.get("group", "折叠文件"), "files": gfiles})

    uncovered: list[dict[str, Any]] = []
    for key, meta in diff_index.items():
        if key not in covered_keys:
            r, p = key
            uncovered.append(
                {
                    "repo": r,
                    "path": p,
                    "added": meta.get("added", 0),
                    "deleted": meta.get("deleted", 0),
                    "category": meta.get("category", "modified"),
                    "gitlab_url": build_gitlab_file_url(mr_urls.get(r, ""), p),
                }
            )

    total_diff_files = len(diff_index)
    covered_count = len(covered_keys)
    repo_heads = {}
    repo_prevs = {}
    repo_hosts: set[str] = set()
    if diff_summary:
        for repo in diff_summary.get("repos", []):
            if repo.get("head_sha"):
                repo_heads[repo["name"]] = repo["head_sha"]
            if repo.get("prev_sha"):
                repo_prevs[repo["name"]] = repo["prev_sha"]
            if repo.get("host"):
                repo_hosts.add(str(repo["host"]).strip().lower())
    for u in mr_urls.values():
        if u:
            repo_hosts.add(detect_git_host(u))

    # Map deterministic file-level dependency hints (from extract_diff_summary v2) to node pairs
    file_to_nodes: dict[tuple[str, str], list[str]] = {}
    for nid, flist in enriched_node_files.items():
        for f in flist:
            file_to_nodes.setdefault((f["repo"], f["path"]), []).append(nid)
    declared_pairs: set[tuple[str, str]] = set()
    for e in spec.get("edges", []):
        declared_pairs.add((e.get("from", ""), e.get("to", "")))
        declared_pairs.add((e.get("to", ""), e.get("from", "")))

    raw_hints = list(diff_summary.get("edge_hints") or []) if diff_summary else []
    unmapped_edge_hints: list[dict[str, str]] = []
    seen_unmapped: set[tuple[str, str]] = set()
    for hint in raw_hints:
        f_from = resolve_ref(str(hint.get("from") or ""))
        f_to = resolve_ref(str(hint.get("to") or ""))
        src_nodes = file_to_nodes.get(f_from, [])
        dst_nodes = file_to_nodes.get(f_to, [])
        for sn in src_nodes:
            for dn in dst_nodes:
                if sn == dn or (sn, dn) in declared_pairs or (sn, dn) in seen_unmapped:
                    continue
                seen_unmapped.add((sn, dn))
                unmapped_edge_hints.append(
                    {
                        "from_node": sn,
                        "to_node": dn,
                        "from_file": f"{f_from[0]}:{f_from[1]}" if f_from[0] else f_from[1],
                        "to_file": f"{f_to[0]}:{f_to[1]}" if f_to[0] else f_to[1],
                        "kind": str(hint.get("kind") or "import"),
                        "evidence": str(hint.get("evidence") or ""),
                    }
                )

    return {
        "has_diff_summary": diff_summary is not None,
        "total_files": total_diff_files,
        "covered_files": covered_count,
        "uncovered": uncovered,
        "ok": (len(uncovered) == 0) if diff_summary is not None else None,
        "insertions": diff_summary["totals"]["insertions"] if diff_summary else None,
        "deletions": diff_summary["totals"]["deletions"] if diff_summary else None,
        "enriched_node_files": enriched_node_files,
        "muted_groups": muted_groups_out,
        "mr_urls": mr_urls,
        "repo_heads": repo_heads,
        "repo_prevs": repo_prevs,
        "hosts": sorted(repo_hosts),
        "edge_hints_total": len(raw_hints),
        "unmapped_edge_hints": unmapped_edge_hints,
    }


def resolve_revision(
    spec: dict[str, Any],
    coverage: dict[str, Any],
    cli_version: str = "",
    cli_rework_id: str = "",
) -> dict[str, Any]:
    raw_rev = dict(spec.get("revision") or {})
    history = list(spec.get("rework_history") or [])

    version = (cli_version or raw_rev.get("version") or "").strip()
    rework_id = (cli_rework_id or raw_rev.get("rework_id") or "").strip()
    if not version and history:
        version = str(history[-1].get("version", "")).strip()
    if not rework_id and history:
        rework_id = str(history[-1].get("rework_id", "")).strip()
    if not version:
        version = "v1"

    head_ref = str(raw_rev.get("head_ref") or "").strip()
    if not head_ref and coverage.get("repo_heads"):
        head_ref = " / ".join(
            f"{k}@{v}" if len(coverage["repo_heads"]) > 1 else v
            for k, v in coverage["repo_heads"].items()
        )
    if not head_ref and history:
        head_ref = str(history[-1].get("sha", "")).strip()

    prev_ref = str(raw_rev.get("prev_ref") or "").strip()
    if not prev_ref and coverage.get("repo_prevs"):
        prev_ref = " / ".join(
            f"{k}@{v}" if len(coverage["repo_prevs"]) > 1 else v
            for k, v in coverage["repo_prevs"].items()
        )

    summary = str(raw_rev.get("summary") or "").strip()
    if not summary and history:
        summary = str(history[-1].get("summary", "")).strip()

    label = f"{version} · {rework_id}" if rework_id else version
    return {
        "version": version,
        "rework_id": rework_id,
        "label": label,
        "head_ref": head_ref,
        "prev_ref": prev_ref,
        "summary": summary,
        "history": history,
    }


def _is_new_ddl_node(node: dict[str, Any], enriched_files: list[dict[str, Any]]) -> bool:
    if node.get("state") != "ddl":
        return False
    if node.get("is_new") is True:
        return True
    if node.get("is_new") is False:
        return False
    diff_files = [f for f in enriched_files if f.get("git_status")]
    return bool(diff_files) and all(f.get("git_status") == "A" for f in diff_files)


def resolve_prd_bindings(
    spec: dict[str, Any],
    coverage: dict[str, Any],
) -> tuple[dict[str, list[str]], list[list[str]]]:
    """Resolve PRD-to-node and PRD-to-edge bindings from explicit fields or deterministic text matching."""
    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    prd_items = spec.get("prd_items", [])

    node_prds: dict[str, list[str]] = {}
    for n in nodes:
        nid = n["id"]
        raw_prds = list(n.get("prds") or []) + list(n.get("prd_ids") or [])
        node_prds[nid] = list(dict.fromkeys(str(p).strip() for p in raw_prds if str(p).strip()))

    # Support bidirectional prd_items[].nodes declaration
    for item in prd_items:
        pid = str(item.get("id") or "").strip()
        if not pid:
            continue
        for nid in item.get("nodes") or []:
            if nid in node_prds and pid not in node_prds[nid]:
                node_prds[nid].append(pid)

    # Deterministic fallback when a prd_item has zero explicit node bindings
    for item in prd_items:
        pid = str(item.get("id") or "").strip()
        if not pid:
            continue
        if any(pid in plist for plist in node_prds.values()):
            continue
        haystack = " ".join(
            str(item.get(k) or "") for k in ("id", "label", "requirement", "actual", "verify")
        ).lower()
        matched_ids: list[str] = []
        for n in nodes:
            nid = n["id"]
            st = n.get("state", "untouched")
            efiles = coverage.get("enriched_node_files", {}).get(nid, [])
            score = 0
            # Direct identifier / filename / repo matches
            tokens: list[str] = [nid.lower(), str(n.get("name") or "").lower()]
            for f in efiles:
                fpath = str(f.get("path") or "").lower()
                if fpath:
                    tokens.append(fpath.rsplit("/", 1)[-1])
                if f.get("repo"):
                    tokens.append(str(f["repo"]).lower())
            for tok in tokens:
                if len(tok) >= 4 and tok in haystack:
                    score += 3
            # Domain / state keyword signals
            if ("ddl" in haystack or "建表" in haystack or "alter" in haystack or "双表" in haystack) and st == "ddl":
                score += 2
            if ("flink" in haystack or "oceanus" in haystack) and ("flink" in str(n.get("name") or "").lower() or "oceanus" in str(n.get("name") or "").lower()):
                score += 3
            if ("kafka" in haystack or "topic" in haystack) and ("kafka" in str(n.get("name") or "").lower() or "topic" in str(n.get("name") or "").lower()):
                score += 2
            if ("回归" in haystack or "既有" in haystack or "构建" in haystack or "静态检查" in haystack) and st in ("guard", "modified"):
                score += 2
            if ("采集" in haystack or "gaql" in haystack or "429" in haystack or "dry-run" in haystack) and (
                "service" in nid.lower() or "cli" in nid.lower() or "api" in nid.lower() or "采集" in str(n.get("name") or "")
            ):
                score += 2
            if ("交付" in haystack or "submission" in haystack or "分支" in haystack) and st in ("modified", "added", "ddl"):
                score += 1
            if score >= 2:
                matched_ids.append(nid)
        # If no node met threshold >= 2, fall back to any node with score >= 1 or all changed nodes
        if not matched_ids:
            matched_ids = [n["id"] for n in nodes if n.get("state") in ("added", "modified", "ddl", "removed")]
        for nid in matched_ids:
            if pid not in node_prds[nid]:
                node_prds[nid].append(pid)

    edge_prds: list[list[str]] = []
    prd_text_map = {
        str(item.get("id") or "").strip(): " ".join(
            str(item.get(k) or "") for k in ("label", "requirement", "actual", "verify")
        ).lower()
        for item in prd_items
        if item.get("id")
    }
    for e in edges:
        raw_e_prds = list(e.get("prds") or []) + list(e.get("prd_ids") or [])
        explicit = list(dict.fromkeys(str(p).strip() for p in raw_e_prds if str(p).strip()))
        if explicit:
            edge_prds.append(explicit)
            continue
        src_p = set(node_prds.get(e.get("from", ""), []))
        dst_p = set(node_prds.get(e.get("to", ""), []))
        inferred = [pid for pid in prd_text_map if pid in src_p and pid in dst_p]
        elbl = (e.get("label") or "").strip().lower()
        if elbl:
            for pid, ptxt in prd_text_map.items():
                if pid not in inferred and (pid in src_p or pid in dst_p) and any(
                    seg in ptxt for seg in (elbl, elbl[:3]) if len(seg) >= 3
                ):
                    inferred.append(pid)
        edge_prds.append(inferred)

    return node_prds, edge_prds


def compute_layout(spec: dict[str, Any]) -> tuple[dict[str, dict[str, float]], float, float, str]:
    """Auto-compute non-overlapping node boxes for `layered` or `pipeline` layout."""
    layout_mode = spec.get("layout", "layered")
    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    by_layer: dict[int, list[dict[str, Any]]] = {}
    for n in nodes:
        layer = int(n.get("layer", 0))
        by_layer.setdefault(layer, []).append(n)

    sorted_layers = sorted(by_layer.keys())
    boxes: dict[str, dict[str, float]] = {}

    if layout_mode == "pipeline":
        max_name_px = max(
            (estimate_text_px(str(n.get("name") or n.get("id") or ""), 14.5, mono=True) for n in nodes),
            default=180.0,
        )
        col_w = round(max(244.0, min(304.0, max_name_px + 34.0)), 1)
        has_edge_labels = any((e.get("label") or "").strip() for e in edges)
        col_gap = 172.0 if has_edge_labels else 148.0
        row_h = 86.0
        row_gap = 58.0
        pad_x = 28.0
        has_headers = bool(spec.get("layer_headers"))

        # Pre-count top-bypass skip edges so top clearance is reserved cleanly
        node_pos_meta: dict[str, tuple[int, int]] = {}
        for ci, l in enumerate(sorted_layers):
            for ri, n in enumerate(by_layer[l]):
                node_pos_meta[n["id"]] = (ci, ri)
        top_bypass_count = 0
        for e in edges:
            sm = node_pos_meta.get(e.get("from", ""))
            dm = node_pos_meta.get(e.get("to", ""))
            if sm and dm and (dm[0] - sm[0]) >= 2 and sm[1] == 0 and dm[1] == 0:
                top_bypass_count += 1

        pad_top = (76.0 if has_headers else 36.0) + (top_bypass_count * 34.0 + 18.0 if top_bypass_count else 0.0)
        pad_bottom = 44.0

        max_rows = max((len(by_layer[l]) for l in sorted_layers), default=1)
        total_w = pad_x * 2 + len(sorted_layers) * col_w + max(0, len(sorted_layers) - 1) * col_gap
        body_h = max(300.0, max_rows * row_h + max(0, max_rows - 1) * row_gap + 24.0)
        total_h = pad_top + body_h + pad_bottom

        for ci, l in enumerate(sorted_layers):
            col_nodes = by_layer[l]
            col_h = len(col_nodes) * row_h + max(0, len(col_nodes) - 1) * row_gap
            start_y = pad_top + (body_h - col_h) / 2.0
            x = pad_x + ci * (col_w + col_gap)
            for ri, n in enumerate(col_nodes):
                y = start_y + ri * (row_h + row_gap)
                boxes[n["id"]] = {
                    "x": x,
                    "y": y,
                    "w": col_w,
                    "h": row_h,
                    "layer": l,
                    "col_idx": ci,
                    "row_idx": ri,
                    "col_rows": len(col_nodes),
                    "col_gap": col_gap,
                }
        return boxes, total_w, total_h, "pipeline"

    # Default: `layered` (top-to-bottom architecture rows with dedicated left layer rail & adaptive same-layer gaps)
    card_h = 82.0
    layer_gap = 116.0
    base_card_gap = 44.0
    pad_y = 38.0

    layer_headers = spec.get("layer_headers") or []
    if layer_headers:
        max_hdr_px = max((estimate_text_px(str(h), 11.5, mono=False) + 22.0 for h in layer_headers), default=58.0)
        rail_tag_w = round(max(58.0, min(176.0, max_hdr_px)), 1)
    else:
        rail_tag_w = 46.0
    rail_w = rail_tag_w + 24.0

    # Estimate how many multi-layer skip/feedback edges will use outer left/right highways
    node_layer_lookup = {n["id"]: int(n.get("layer", 0)) for n in nodes}
    layer_rank_map = {l: i for i, l in enumerate(sorted_layers)}
    skip_edge_count = 0
    row_min_gap: dict[int, float] = {l: base_card_gap for l in sorted_layers}
    for e in edges:
        fl = node_layer_lookup.get(e.get("from", ""))
        tl = node_layer_lookup.get(e.get("to", ""))
        if fl is None or tl is None:
            continue
        if fl == tl:
            lbl = (e.get("label") or "").strip()
            if lbl:
                lbl_w = max(72.0, min(192.0, estimate_text_px(lbl, 12.5, mono=False) + 22.0))
                row_min_gap[fl] = max(row_min_gap[fl], round(lbl_w + 38.0, 1))
        elif abs(layer_rank_map[tl] - layer_rank_map[fl]) >= 2:
            skip_edge_count += 1

    highway_w = max(58.0, min(116.0, 34.0 + ((skip_edge_count + 1) // 2) * 16.0))
    max_name_px = max(
        (estimate_text_px(str(n.get("name") or n.get("id") or ""), 14.5, mono=True) for n in nodes),
        default=180.0,
    )
    target_card_w = round(max(244.0, min(296.0, max_name_px + 38.0)), 1)

    req_usable_w = 780.0
    for l in sorted_layers:
        cnt = len(by_layer[l])
        rgap = row_min_gap[l]
        req_usable_w = max(req_usable_w, cnt * target_card_w + max(0, cnt - 1) * rgap)
    usable_w = min(1240.0, req_usable_w)
    grid_left = rail_w + highway_w
    canvas_w = round(grid_left + usable_w + highway_w, 1)

    for li, l in enumerate(sorted_layers):
        row_nodes = by_layer[l]
        count = len(row_nodes)
        rgap = row_min_gap[l]
        ideal_w = min(target_card_w, (usable_w - max(0, count - 1) * rgap) / max(1, count))
        ideal_w = max(184.0, ideal_w)
        row_total_w = count * ideal_w + max(0, count - 1) * rgap
        start_x = grid_left + (usable_w - row_total_w) / 2.0
        y = pad_y + li * (card_h + layer_gap)
        for ci, n in enumerate(row_nodes):
            x = start_x + ci * (ideal_w + rgap)
            boxes[n["id"]] = {
                "x": x,
                "y": y,
                "w": ideal_w,
                "h": card_h,
                "layer": l,
                "rail_w": rail_w,
                "rail_tag_w": rail_tag_w,
                "canvas_w": canvas_w,
            }

    canvas_h = pad_y * 2 + len(sorted_layers) * card_h + max(0, len(sorted_layers) - 1) * layer_gap + 24.0
    return boxes, canvas_w, canvas_h, "layered"


def _ortho_path(points: list[tuple[float, float]], radius: float = 10.0) -> str:
    """Build a rounded orthogonal SVG path, dropping collinear or zero-length segments."""
    cleaned: list[tuple[float, float]] = []
    for pt in points:
        if not cleaned or (abs(pt[0] - cleaned[-1][0]) > 0.3 or abs(pt[1] - cleaned[-1][1]) > 0.3):
            cleaned.append(pt)
    # Remove intermediate collinear points
    simplified: list[tuple[float, float]] = []
    for pt in cleaned:
        while len(simplified) >= 2:
            a, b = simplified[-2], simplified[-1]
            same_x = abs(a[0] - b[0]) < 0.3 and abs(b[0] - pt[0]) < 0.3
            same_y = abs(a[1] - b[1]) < 0.3 and abs(b[1] - pt[1]) < 0.3
            if same_x or same_y:
                simplified.pop()
            else:
                break
        simplified.append(pt)
    if len(simplified) < 2:
        return ""
    if len(simplified) == 2:
        (x1, y1), (x2, y2) = simplified
        return f"M {x1:.1f} {y1:.1f} L {x2:.1f} {y2:.1f}"

    cmds = [f"M {simplified[0][0]:.1f} {simplified[0][1]:.1f}"]
    for i in range(1, len(simplified) - 1):
        px, py = simplified[i - 1]
        cx, cy = simplified[i]
        nx, ny = simplified[i + 1]
        v1x, v1y = cx - px, cy - py
        v2x, v2y = nx - cx, ny - cy
        len1 = (v1x * v1x + v1y * v1y) ** 0.5
        len2 = (v2x * v2x + v2y * v2y) ** 0.5
        r = min(radius, len1 / 2.0, len2 / 2.0)
        if r < 1.0:
            cmds.append(f"L {cx:.1f} {cy:.1f}")
            continue
        b1x, b1y = cx - (v1x / len1) * r, cy - (v1y / len1) * r
        b2x, b2y = cx + (v2x / len2) * r, cy + (v2y / len2) * r
        cmds.append(f"L {b1x:.1f} {b1y:.1f}")
        cmds.append(f"Q {cx:.1f} {cy:.1f} {b2x:.1f} {b2y:.1f}")
    cmds.append(f"L {simplified[-1][0]:.1f} {simplified[-1][1]:.1f}")
    return " ".join(cmds)


def build_edge_geometry(
    edges: list[dict[str, Any]],
    boxes: dict[str, dict[str, float]],
    layout_mode: str,
) -> tuple[list[dict[str, Any]], float]:
    """Compute non-crossing rounded orthogonal SVG paths with per-side port allocation."""
    valid_edges = [(idx, e) for idx, e in enumerate(edges) if e.get("from") in boxes and e.get("to") in boxes]
    max_node_bottom = max((b["y"] + b["h"] for b in boxes.values()), default=360.0)
    min_node_top = min((b["y"] for b in boxes.values()), default=90.0)
    extra_bottom_h = 0.0
    geoms: list[dict[str, Any]] = []

    if layout_mode == "pipeline":
        # Pass 1: classify route kind and exact attachment sides per edge
        classified: list[dict[str, Any]] = []
        side_ports: dict[tuple[str, str], list[tuple[float, int]]] = {}

        for idx, e in valid_edges:
            src = boxes[e["from"]]
            dst = boxes[e["to"]]
            src_col = int(src.get("col_idx", 0))
            dst_col = int(dst.get("col_idx", 0))
            src_row = int(src.get("row_idx", 0))
            dst_row = int(dst.get("row_idx", 0))
            src_rows = int(src.get("col_rows", 1))
            dst_rows = int(dst.get("col_rows", 1))
            col_span = dst_col - src_col

            if col_span == 0:
                if abs(dst_row - src_row) == 1:
                    kind = "same_col_direct"
                    src_side = "bottom" if dst_row > src_row else "top"
                    dst_side = "top" if dst_row > src_row else "bottom"
                else:
                    kind = "same_col_gutter"
                    src_side = "right"
                    dst_side = "right"
            elif col_span == 1:
                kind = "adjacent"
                src_side = "right"
                dst_side = "left"
            elif col_span >= 2:
                if src_row == 0 and dst_row == 0:
                    kind = "bypass_top"
                    src_side = "top"
                    dst_side = "top"
                elif src_row == src_rows - 1 and dst_row == dst_rows - 1:
                    kind = "bypass_bottom"
                    src_side = "bottom"
                    dst_side = "bottom"
                else:
                    kind = "bypass_gutter_bottom"
                    src_side = "right"
                    dst_side = "left"
            else:
                kind = "feedback_bottom"
                src_side = "bottom" if src_row == src_rows - 1 else "right"
                dst_side = "bottom" if dst_row == dst_rows - 1 else "left"

            src_sort = dst["y"] + dst["h"] / 2.0 if src_side in ("left", "right") else dst["x"] + dst["w"] / 2.0
            dst_sort = src["y"] + src["h"] / 2.0 if dst_side in ("left", "right") else src["x"] + src["w"] / 2.0
            if kind == "bypass_gutter_bottom":
                # Keep bottom-bypass exits/entries ordered cleanly below adjacent edges
                src_sort = max_node_bottom + 100.0
                dst_sort = max_node_bottom + 100.0

            side_ports.setdefault((e["from"], src_side), []).append((src_sort, idx))
            side_ports.setdefault((e["to"], dst_side), []).append((dst_sort, idx))
            classified.append(
                {
                    "idx": idx,
                    "edge": e,
                    "src": src,
                    "dst": dst,
                    "kind": kind,
                    "src_side": src_side,
                    "dst_side": dst_side,
                }
            )

        # Pass 2: compute per-side sorted port coordinates (eliminates cross-side skew & stacked arrows)
        port_pos: dict[tuple[str, str, int], tuple[float, float]] = {}
        side_totals: dict[tuple[str, str], int] = {}
        for (nid, side), entries in side_ports.items():
            entries.sort(key=lambda item: (item[0], item[1]))
            box = boxes[nid]
            tot = len(entries)
            side_totals[(nid, side)] = tot
            for rank, (_, e_idx) in enumerate(entries):
                frac = 0.5 if tot == 1 else (0.28 + 0.44 * (rank / (tot - 1)))
                if side == "right":
                    port_pos[(nid, side, e_idx)] = (box["x"] + box["w"], box["y"] + box["h"] * frac)
                elif side == "left":
                    port_pos[(nid, side, e_idx)] = (box["x"] - 4.0, box["y"] + box["h"] * frac)
                elif side == "top":
                    # Stay clear of top-left repo-tag and top-right rw-tag shoulder badges
                    tfrac = 0.68 if tot == 1 else (0.58 + 0.18 * (rank / (tot - 1)))
                    port_pos[(nid, side, e_idx)] = (box["x"] + box["w"] * tfrac, box["y"])
                else:  # bottom
                    bfrac = 0.5 if tot == 1 else (0.32 + 0.36 * (rank / (tot - 1)))
                    port_pos[(nid, side, e_idx)] = (box["x"] + box["w"] * bfrac, box["y"] + box["h"])

        # Corridor allocation for adjacent stepped edges and bypass lanes
        adj_corridor_totals: dict[tuple[int, int], int] = {}
        for item in classified:
            if item["kind"] == "adjacent":
                ck = (int(item["src"]["col_idx"]), int(item["dst"]["col_idx"]))
                adj_corridor_totals[ck] = adj_corridor_totals.get(ck, 0) + 1
        adj_corridor_seen: dict[tuple[int, int], int] = {}
        top_lane_idx = 0
        bottom_lane_idx = 0
        gutter_use_count: dict[int, int] = {}

        for item in classified:
            idx = item["idx"]
            e = item["edge"]
            src = item["src"]
            dst = item["dst"]
            kind = item["kind"]
            src_side = item["src_side"]
            dst_side = item["dst_side"]
            x1, y1 = port_pos[(e["from"], src_side, idx)]
            x2, y2 = port_pos[(e["to"], dst_side, idx)]
            col_gap = float(src.get("col_gap", 168.0))
            corridor_x1: float | None = None
            corridor_x2: float | None = None
            label_dir = "above"

            if kind == "same_col_direct":
                # Clean straight vertical arrow between adjacent cards in the same column
                cx = (x1 + x2) / 2.0
                if dst_side == "top":
                    pts = [(cx, src["y"] + src["h"]), (cx, dst["y"] - 4.0)]
                else:
                    pts = [(cx, src["y"]), (cx, dst["y"] + dst["h"] + 4.0)]
                d = _ortho_path(pts)
                lx, ly = cx + 10.0, (pts[0][1] + pts[1][1]) / 2.0
                label_dir = "right"
            elif kind == "same_col_gutter":
                gx = src["x"] + src["w"] + 26.0
                pts = [(x1, y1), (gx, y1), (gx, y2), (dst["x"] + dst["w"] + 4.0, y2)]
                d = _ortho_path(pts)
                lx, ly = gx + 10.0, (y1 + y2) / 2.0
                label_dir = "right"
            elif kind == "bypass_top":
                lane_y = min_node_top - 26.0 - top_lane_idx * 34.0
                top_lane_idx += 1
                pts = [(x1, src["y"]), (x1, lane_y), (x2, lane_y), (x2, dst["y"] - 4.0)]
                d = _ortho_path(pts)
                lx, ly = (x1 + x2) / 2.0, lane_y - 16.0
                label_dir = "above"
            elif kind == "bypass_bottom":
                lane_y = max_node_bottom + 28.0 + bottom_lane_idx * 32.0
                bottom_lane_idx += 1
                extra_bottom_h = max(extra_bottom_h, (lane_y + 34.0) - max_node_bottom)
                pts = [(x1, src["y"] + src["h"]), (x1, lane_y), (x2, lane_y), (x2, dst["y"] + dst["h"] + 4.0)]
                d = _ortho_path(pts)
                lx, ly = (x1 + x2) / 2.0, lane_y + 18.0
                label_dir = "below"
            elif kind in ("bypass_gutter_bottom", "feedback_bottom"):
                lane_y = max_node_bottom + 28.0 + bottom_lane_idx * 32.0
                bottom_lane_idx += 1
                extra_bottom_h = max(extra_bottom_h, (lane_y + 34.0) - max_node_bottom)
                src_col = int(src["col_idx"])
                dst_col = int(dst["col_idx"])
                sg_idx = gutter_use_count.get(src_col, 0)
                gutter_use_count[src_col] = sg_idx + 1
                dg_key = dst_col - 1
                dg_idx = gutter_use_count.get(dg_key, 0)
                gutter_use_count[dg_key] = dg_idx + 1

                pts = []
                if src_side == "bottom":
                    pts.append((x1, src["y"] + src["h"]))
                    pts.append((x1, lane_y))
                    hx1 = x1
                else:
                    sgx = src["x"] + src["w"] + min(col_gap * 0.28, 24.0 + sg_idx * 14.0)
                    pts.extend([(x1, y1), (sgx, y1), (sgx, lane_y)])
                    hx1 = sgx

                if dst_side == "bottom":
                    pts.append((x2, lane_y))
                    pts.append((x2, dst["y"] + dst["h"] + 4.0))
                    hx2 = x2
                else:
                    dgx = dst["x"] - min(col_gap * 0.28, 24.0 + dg_idx * 14.0)
                    pts.extend([(dgx, lane_y), (dgx, y2), (x2, y2)])
                    hx2 = dgx

                d = _ortho_path(pts)
                lx, ly = (hx1 + hx2) / 2.0, lane_y + 18.0
                label_dir = "below"
            else:
                # Adjacent left-to-right edge
                # Snap single-port same-row edge to crisp horizontal line
                if int(src.get("row_idx", 0)) == int(dst.get("row_idx", 0)) and abs(y1 - y2) <= 22.0:
                    if side_totals.get((e["to"], "left"), 1) == 1:
                        y2 = y1
                    elif side_totals.get((e["from"], "right"), 1) == 1:
                        y1 = y2
                corridor_x1, corridor_x2 = x1, x2
                if abs(y1 - y2) < 2.0:
                    d = _ortho_path([(x1, y1), (x2, y2)])
                    lx, ly = (x1 + x2) / 2.0, y1 - 16.0
                    label_dir = "above"
                else:
                    ck = (int(src["col_idx"]), int(dst["col_idx"]))
                    c_idx = adj_corridor_seen.get(ck, 0)
                    adj_corridor_seen[ck] = c_idx + 1
                    c_tot = max(1, adj_corridor_totals.get(ck, 1))
                    frac = 0.42 if c_tot == 1 else (0.24 + 0.46 * (c_idx / (c_tot - 1)))
                    mid_x = x1 + (x2 - x1) * frac
                    d = _ortho_path([(x1, y1), (mid_x, y1), (mid_x, y2), (x2, y2)])
                    # Place label on the longer horizontal arm (offset above line so stroke stays visible)
                    arm1_len = abs(mid_x - x1)
                    arm2_len = abs(x2 - mid_x)
                    if arm2_len >= arm1_len:
                        lx, ly = (mid_x + x2) / 2.0, y2 - 16.0
                    else:
                        lx, ly = (x1 + mid_x) / 2.0, y1 - 16.0
                    label_dir = "above"

            geoms.append(
                {
                    "edge": e,
                    "edge_idx": idx,
                    "d": d,
                    "lx": lx,
                    "ly": ly,
                    "corridor_x1": corridor_x1,
                    "corridor_x2": corridor_x2,
                    "label_dir": label_dir,
                }
            )
        return geoms, extra_bottom_h

    # Layered (top-to-bottom) layout routing with zero-card-crossing outer highways for skip/feedback edges
    rail_w = max((float(b.get("rail_w", 60.0)) for b in boxes.values()), default=60.0)
    canvas_w_est = max((float(b.get("canvas_w", 960.0)) for b in boxes.values()), default=960.0)
    min_node_left = min((b["x"] for b in boxes.values()), default=rail_w + 58.0)
    max_node_right = max((b["x"] + b["w"] for b in boxes.values()), default=canvas_w_est - 58.0)
    canvas_mid_x = (min_node_left + max_node_right) / 2.0

    # Group distinct sorted layers so adjacent layer index difference is exact even if layer numbers have gaps
    sorted_layers = sorted({int(b["layer"]) for b in boxes.values()})
    layer_rank = {l: i for i, l in enumerate(sorted_layers)}

    def _v_segment_hits_card(x: float, ya: float, yb: float, ignore: set[str]) -> bool:
        lo, hi = min(ya, yb), max(ya, yb)
        for nid, b in boxes.items():
            if nid in ignore:
                continue
            if b["x"] + 1.0 < x < b["x"] + b["w"] - 1.0 and hi > b["y"] + 1.0 and lo < b["y"] + b["h"] - 1.0:
                return True
        return False

    def _h_segment_hits_card(y: float, xa: float, xb: float, ignore: set[str]) -> bool:
        lo, hi = min(xa, xb), max(xa, xb)
        for nid, b in boxes.items():
            if nid in ignore:
                continue
            if b["y"] + 1.0 < y < b["y"] + b["h"] - 1.0 and hi > b["x"] + 1.0 and lo < b["x"] + b["w"] - 1.0:
                return True
        return False

    # Pass 1: assign exit/entry sides per edge so upward & downward edges never collide on the same port
    layered_ports: dict[tuple[str, str], list[tuple[float, int]]] = {}
    layered_meta: list[dict[str, Any]] = []
    corridor_totals: dict[tuple[int, int], int] = {}

    for idx, e in valid_edges:
        src = boxes[e["from"]]
        dst = boxes[e["to"]]
        sr = layer_rank[int(src["layer"])]
        dr = layer_rank[int(dst["layer"])]
        if sr == dr:
            src_side = "right" if dst["x"] >= src["x"] else "left"
            dst_side = "left" if dst["x"] >= src["x"] else "right"
            sort_s = dst["y"] + dst["h"] / 2.0
            sort_d = src["y"] + src["h"] / 2.0
        elif dr > sr:
            src_side = "bottom"
            dst_side = "top"
            sort_s = dst["x"] + dst["w"] / 2.0
            sort_d = src["x"] + src["w"] / 2.0
            if dr - sr == 1:
                ck = (sr, dr)
                corridor_totals[ck] = corridor_totals.get(ck, 0) + 1
        else:
            src_side = "top"
            dst_side = "bottom"
            sort_s = dst["x"] + dst["w"] / 2.0
            sort_d = src["x"] + src["w"] / 2.0
            if sr - dr == 1:
                ck = (sr, dr)
                corridor_totals[ck] = corridor_totals.get(ck, 0) + 1
        layered_ports.setdefault((e["from"], src_side), []).append((sort_s, idx))
        layered_ports.setdefault((e["to"], dst_side), []).append((sort_d, idx))
        layered_meta.append({"idx": idx, "edge": e, "src": src, "dst": dst, "sr": sr, "dr": dr, "src_side": src_side, "dst_side": dst_side})

    lport_pos: dict[tuple[str, str, int], tuple[float, float]] = {}
    for (nid, side), entries in layered_ports.items():
        entries.sort(key=lambda item: (item[0], item[1]))
        b = boxes[nid]
        tot = len(entries)
        for rank, (_, e_idx) in enumerate(entries):
            frac = 0.5 if tot == 1 else (0.20 + 0.60 * (rank / (tot - 1)))
            if side == "bottom":
                lport_pos[(nid, side, e_idx)] = (b["x"] + b["w"] * frac, b["y"] + b["h"])
            elif side == "top":
                lport_pos[(nid, side, e_idx)] = (b["x"] + b["w"] * frac, b["y"])
            elif side == "right":
                lport_pos[(nid, side, e_idx)] = (b["x"] + b["w"], b["y"] + b["h"] * frac)
            else:
                lport_pos[(nid, side, e_idx)] = (b["x"], b["y"] + b["h"] * frac)

    corridor_seen: dict[tuple[int, int], int] = {}
    left_highway_idx = 0
    right_highway_idx = 0

    for item in layered_meta:
        idx = item["idx"]
        e = item["edge"]
        src = item["src"]
        dst = item["dst"]
        sr = item["sr"]
        dr = item["dr"]
        src_side = item["src_side"]
        dst_side = item["dst_side"]
        x1, y1 = lport_pos[(e["from"], src_side, idx)]
        x2, y2 = lport_pos[(e["to"], dst_side, idx)]
        ignore = {e["from"], e["to"]}
        label_dir = "above"
        corridor_x1: float | None = None
        corridor_x2: float | None = None

        if sr == dr:
            x2_adj = x2 - 4.0 if dst_side == "left" else x2 + 4.0
            y_mid = (y1 + y2) / 2.0
            if not _h_segment_hits_card(y_mid, x1, x2_adj, ignore):
                d = _ortho_path([(x1, y_mid), (x2_adj, y_mid)])
                corridor_x1, corridor_x2 = min(x1, x2_adj), max(x1, x2_adj)
                lx, ly = (x1 + x2_adj) / 2.0, y_mid - 18.0
            else:
                # Non-adjacent same-layer cards: hop cleanly above the row
                hop_y = src["y"] - 22.0
                d = _ortho_path([(src["x"] + src["w"] * 0.5, src["y"]), (src["x"] + src["w"] * 0.5, hop_y), (dst["x"] + dst["w"] * 0.5, hop_y), (dst["x"] + dst["w"] * 0.5, dst["y"] - 4.0)])
                lx, ly = (src["x"] + dst["x"] + dst["w"]) / 2.0, hop_y - 16.0
        elif abs(dr - sr) == 1:
            y2_adj = dst["y"] - 4.0 if dr > sr else dst["y"] + dst["h"] + 4.0
            if abs(x1 - x2) < 4.0 and not _v_segment_hits_card(x1, y1, y2_adj, ignore):
                d = _ortho_path([(x1, y1), (x1, y2_adj)])
                lx, ly = x1 + 10.0, (y1 + y2_adj) / 2.0
                label_dir = "right"
            else:
                ck = (sr, dr)
                c_idx = corridor_seen.get(ck, 0)
                corridor_seen[ck] = c_idx + 1
                c_tot = max(1, corridor_totals.get(ck, 1))
                frac = 0.5 if c_tot == 1 else (0.24 + 0.52 * (c_idx / (c_tot - 1)))
                mid_y = y1 + (y2_adj - y1) * frac
                d = _ortho_path([(x1, y1), (x1, mid_y), (x2, mid_y), (x2, y2_adj)])
                lx, ly = (x1 + x2) / 2.0, mid_y - 16.0
        else:
            # Multi-layer skip or feedback edge: route via obstacle-free left/right outer highway strictly outside layer rail
            y2_adj = dst["y"] - 4.0 if dr > sr else dst["y"] + dst["h"] + 4.0
            avg_x = (x1 + x2) / 2.0
            use_left = avg_x <= canvas_mid_x
            if use_left:
                lane = left_highway_idx
                left_highway_idx += 1
                gx = max(rail_w + 10.0, min_node_left - 18.0 - lane * 14.0)
            else:
                lane = right_highway_idx
                right_highway_idx += 1
                gx = min(canvas_w_est - 10.0, max_node_right + 18.0 + lane * 14.0)

            step = 20.0 + (lane % 4) * 12.0
            if dr > sr:
                y_out = y1 + step
                y_in = dst["y"] - step
            else:
                y_out = y1 - step
                y_in = dst["y"] + dst["h"] + step

            pts = [(x1, y1), (x1, y_out), (gx, y_out), (gx, y_in), (x2, y_in), (x2, y2_adj)]
            d = _ortho_path(pts)
            # Place label along the longer horizontal corridor arm so it never collides with outer canvas boundary or cards
            if abs(x2 - gx) >= abs(x1 - gx):
                lx, ly = (x2 + gx) / 2.0, y_in - 16.0
            else:
                lx, ly = (x1 + gx) / 2.0, y_out - 16.0
            label_dir = "above"

        geoms.append({"edge": e, "edge_idx": idx, "d": d, "lx": lx, "ly": ly, "corridor_x1": corridor_x1, "corridor_x2": corridor_x2, "label_dir": label_dir})
    return geoms, extra_bottom_h


def build_phases(spec: dict[str, Any], lang: str = "zh") -> list[dict[str, Any]]:
    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    anim_mode = spec.get("animation_mode", "standard")
    is_en = lang == "en"
    has_removed = any(n.get("state") == "removed" for n in nodes) or any(
        e.get("state") == "removed" for e in edges
    )
    has_mod = any(n.get("state") in ("modified", "ddl") for n in nodes) or any(
        e.get("state") == "modified" for e in edges
    )
    has_added = any(n.get("state") == "added" for n in nodes) or any(
        e.get("state") == "added" for e in edges
    )

    if anim_mode == "migration":
        phases: list[dict[str, Any]] = [
            {
                "id": "before",
                "label": "Legacy" if is_en else "旧链路",
                "dot": "var(--muted)",
                "title": "Before · Legacy Pipeline" if is_en else "Before · 迁移前旧链路",
                "sub": spec.get(
                    "before_caption",
                    "Existing data ingestion and downstream read path prior to migration"
                    if is_en
                    else "迁移前既有数据同步与下游读链路",
                ),
                "dur": 1900,
            }
        ]
        if has_added:
            phases.append(
                {
                    "id": "diff-add",
                    "label": "1. Dual-Write" if is_en else "1.双写并轨",
                    "dot": "var(--green)",
                    "title": "Stage 1 · Dual-Write & Reconciliation" if is_en else "Stage 1 · 新链并轨与双写对账",
                    "sub": spec.get(
                        "added_caption",
                        "Green new path runs side-by-side with legacy path for reconciliation"
                        if is_en
                        else "绿框新链路与新表上线并轨，此时新旧链路共存便于数据对账",
                    ),
                    "dur": 2600,
                }
            )
        if has_removed or has_mod:
            phases.append(
                {
                    "id": "diff-cutover",
                    "label": "2. Cutover" if is_en else "2.切读下线",
                    "dot": "var(--red)",
                    "title": "Stage 2 · Read Cutover & Legacy Sunset" if is_en else "Stage 2 · 下游切读 & 旧链路下线",
                    "sub": spec.get(
                        "cutover_caption",
                        "Amber marks downstream cutover & DDL activation; red dashed marks sunset jobs"
                        if is_en
                        else "琥珀标示下游切读与 DDL 生效，红虚线标示被替代旧任务下线",
                    ),
                    "dur": 2600,
                }
            )
        phases.append(
            {
                "id": "after",
                "label": "Settled" if is_en else "稳态",
                "dot": "var(--primary)",
                "title": "After · Post-Migration Steady State" if is_en else "After · 迁移后新稳态",
                "sub": spec.get(
                    "after_caption",
                    "Legacy path retired; amber risk edges & pre-deploy steps remain highlighted"
                    if is_en
                    else "旧任务已退场，仅保留琥珀关注边与上线切流红灯步骤",
                ),
                "dur": 3300,
            }
        )
        return phases

    if anim_mode == "lineage":
        phases = [
            {
                "id": "before",
                "label": "Baseline" if is_en else "旧模型",
                "dot": "var(--muted)",
                "title": "Before · Baseline Warehouse Layers" if is_en else "Before · 变更前数仓分层模型",
                "sub": spec.get(
                    "before_caption",
                    "Baseline ODS / DWD / DWS / VIEW lineage and existing downstream dependencies"
                    if is_en
                    else "基线 ODS / DWD / DWS / VIEW 分层结构与既有报表依赖",
                ),
                "dur": 1900,
            }
        ]
        if has_added or has_removed or any(n.get("state") == "ddl" for n in nodes):
            phases.append(
                {
                    "id": "diff-ddl",
                    "label": "1. Schema / DDL" if is_en else "1.表与DDL变更",
                    "dot": "var(--red)",
                    "title": "Stage 1 · Table & Column Schema DDL" if is_en else "Stage 1 · 表结构 / 字段增删与 DDL 变更",
                    "sub": spec.get(
                        "ddl_caption",
                        "Red marks DDL column additions/removals; green marks new tables — click cards for schema delta chips"
                        if is_en
                        else "红框标示加列/删列 DDL 变更，绿框为新增分层表，点击卡片看字段 Delta 胶囊",
                    ),
                    "dur": 2600,
                }
            )
        if has_mod or any(e.get("risk") for e in edges):
            phases.append(
                {
                    "id": "diff-impact",
                    "label": "2. Lineage Impact" if is_en else "2.口径与血缘波及",
                    "dot": "var(--amber)",
                    "title": "Stage 2 · Metric Semantics & Risk Lineage" if is_en else "Stage 2 · 下游口径变化与高危血缘边",
                    "sub": spec.get(
                        "impact_caption",
                        "Amber highlights metric/aggregation changes & fanout risk edges; dashed gray marks untouched guard tables"
                        if is_en
                        else "琥珀标示口径/聚合语义变化与防膨胀风险边，灰虚线为红线隔离的未动表",
                    ),
                    "dur": 2700,
                }
            )
        phases.append(
            {
                "id": "after",
                "label": "After" if is_en else "新稳态",
                "dot": "var(--primary)",
                "title": "After · Post-Change Steady State" if is_en else "After · 变更后数仓稳态",
                "sub": spec.get(
                    "after_caption",
                    "Converges to high-risk SQL edges and backfill checklists; click nodes for table contracts & column diffs"
                    if is_en
                    else "收敛到只需人工复核的高危 SQL 边与上线回刷红灯步骤；点击节点看表契约与字段 Diff",
                ),
                "dur": 3300,
            }
        )
        return phases

    phases = [
        {
            "id": "before",
            "label": "Before" if is_en else "改前",
            "dot": "var(--muted)",
            "title": "Before · Baseline Architecture" if is_en else "Before · 改动前结构",
            "sub": spec.get(
                "before_caption",
                "Existing baseline architecture (untouched anchor modules stay steady throughout)"
                if is_en
                else "基线既有结构（未触碰模块全程静止锚定）",
            ),
            "dur": 1900,
        }
    ]
    if has_removed:
        phases.append(
            {
                "id": "diff-rem",
                "label": "Removed" if is_en else "移除/替换",
                "dot": "var(--red)",
                "title": "Diff · Removed Modules & Edges" if is_en else "Diff · 移除旧结构与旧连线",
                "sub": spec.get(
                    "removed_caption",
                    "Red dashed highlights deleted, retired, or replaced components and dependencies"
                    if is_en
                    else "红虚线标示本次被删除、下线或替换的旧节点与依赖",
                ),
                "dur": 2100,
            }
        )
    if has_mod:
        phases.append(
            {
                "id": "diff-mod",
                "label": "Modified" if is_en else "改既有",
                "dot": "var(--amber)",
                "title": "Diff · Modified Modules & Schema" if is_en else "Diff · 改动既有模块 / 表结构",
                "sub": spec.get(
                    "modified_caption",
                    "Amber dashed highlights modified existing modules; red marks DDL schema changes"
                    if is_en
                    else "琥珀虚线为既有业务改动，红框为表结构 DDL 变更",
                ),
                "dur": 2200,
            }
        )
    if has_added:
        phases.append(
            {
                "id": "diff-add",
                "label": "Added" if is_en else "新增",
                "dot": "var(--green)",
                "title": "Diff · Added Modules & Flows" if is_en else "Diff · 新增模块与连线",
                "sub": spec.get(
                    "added_caption",
                    "Green cards and animated flowing edges mark newly introduced components"
                    if is_en
                    else "绿框与流动连线为本次新增实现",
                ),
                "dur": 2500,
            }
        )
    phases.append(
        {
            "id": "after",
            "label": "After" if is_en else "改后",
            "dot": "var(--primary)",
            "title": "After · Final Steady State" if is_en else "After · 最终稳态",
            "sub": spec.get(
                "after_caption",
                "Amber risk edges and DDL markers remain visible; click any node for impact & direct diff links"
                if is_en
                else "仅保留琥珀风险边与 DDL 标记；点击节点看 1 句影响与 Diff 直跳",
            ),
            "dur": 3200,
        }
    )
    return phases


def estimate_text_px(text: str, font_size: float = 14.0, mono: bool = False) -> float:
    ascii_factor = 0.62 if mono else 0.56
    cjk_factor = 1.04
    total = 0.0
    for ch in text:
        total += font_size * (cjk_factor if ord(ch) > 127 else ascii_factor)
    return total


def fit_svg_text(text: str, max_px: float, font_size: float = 14.0, mono: bool = False) -> str:
    if estimate_text_px(text, font_size, mono) <= max_px:
        return text
    ellipsis_px = font_size * 0.9
    budget = max(font_size, max_px - ellipsis_px)
    acc = 0.0
    out: list[str] = []
    ascii_factor = 0.62 if mono else 0.56
    cjk_factor = 1.04
    for ch in text:
        w = font_size * (cjk_factor if ord(ch) > 127 else ascii_factor)
        if acc + w > budget:
            break
        out.append(ch)
        acc += w
    return "".join(out).rstrip() + "…"


def truncate_label(text: str, max_chars: int = 24) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1] + "…"


def render_html(
    spec: dict[str, Any],
    coverage: dict[str, Any],
    revision: dict[str, Any] | None = None,
    lang: str = "auto",
    alt_lang_href: str = "",
    gallery_href: str = "",
) -> str:
    eff_lang = detect_lang(spec, lang)
    tr = I18N[eff_lang]
    rev = revision or resolve_revision(spec, coverage)
    anim_mode = spec.get("animation_mode", "standard")
    boxes, canvas_w, canvas_h, layout_mode = compute_layout(spec)
    edge_geoms, extra_bottom_h = build_edge_geometry(spec.get("edges", []), boxes, layout_mode)
    if extra_bottom_h > 0:
        canvas_h = max(canvas_h, max((b["y"] + b["h"] for b in boxes.values()), default=360.0) + extra_bottom_h + 16.0)
    phases = build_phases(spec, lang=eff_lang)
    phases_i18n = {
        "zh": build_phases(spec, lang="zh"),
        "en": build_phases(spec, lang="en"),
    }
    latest_history_nodes = set(rev["history"][-1].get("nodes", [])) if len(rev["history"]) >= 2 else set()

    # L0 Swimlane bands & layer headers (both `pipeline` columns and `layered` horizontal bands)
    lane_svg_parts: list[str] = []
    lane_header_rects: list[tuple[float, float, float, float]] = []
    layer_headers = spec.get("layer_headers") or []
    if layout_mode == "pipeline":
        col_x_map: dict[int, tuple[float, float, float, int]] = {}
        for box in boxes.values():
            ci = int(box.get("col_idx", 0))
            if ci not in col_x_map:
                col_x_map[ci] = (box["x"], box["w"], float(box.get("col_gap", 168.0)), int(box["layer"]))
        for ci, (cx, cw, cgap, raw_layer) in sorted(col_x_map.items()):
            hlbl = str(layer_headers[ci]) if ci < len(layer_headers) else f"L{ci}"
            band_cls = "swimlane-band band-alt" if (ci % 2 == 1) else "swimlane-band"
            lane_header_rects.append((cx - 4.0, 10.0, cx + cw + 4.0, 46.0))
            lane_svg_parts.append(
                f'<g class="lane-group" data-band-layer="{raw_layer}">'
                f'<rect class="{band_cls}" x="{cx - 12:.1f}" y="8" width="{cw + 24:.1f}" height="{canvas_h - 18:.1f}" rx="14" />'
                f'<g class="lane-header" data-band-trigger="{raw_layer}">'
                f'<rect x="{cx:.1f}" y="14" width="{cw:.1f}" height="28" rx="7" '
                f'fill="var(--surface)" stroke="var(--border)" />'
                f'<text x="{cx + cw / 2:.1f}" y="33" text-anchor="middle" '
                f'fill="var(--text)" font-size="13" font-weight="600">{esc(hlbl)}</text>'
                f'</g></g>'
            )
            if ci > 0:
                div_x = cx - cgap / 2.0
                lane_svg_parts.append(
                    f'<line x1="{div_x:.1f}" y1="50" x2="{div_x:.1f}" y2="{canvas_h - 16:.1f}" '
                    f'stroke="var(--border-soft)" stroke-width="1" stroke-dasharray="3 5" />'
                )
    else:
        # Layered horizontal swimlane bands with dedicated obstacle-free left label rail
        layer_rows_map: dict[int, tuple[float, float, float]] = {}
        for box in boxes.values():
            lv = int(box["layer"])
            if lv not in layer_rows_map:
                layer_rows_map[lv] = (box["y"], box["h"], float(box.get("rail_tag_w", 58.0)))
        for li, (lv, (ry, rh, rail_tag_w)) in enumerate(sorted(layer_rows_map.items())):
            hlbl = str(layer_headers[li]) if li < len(layer_headers) else f"L{li}"
            band_cls = "swimlane-band band-alt" if (li % 2 == 1) else "swimlane-band"
            band_y = max(6.0, ry - 20.0)
            band_h = rh + 36.0
            short_hlbl = fit_svg_text(hlbl, max_px=rail_tag_w - 16.0, font_size=11.5, mono=False)
            tag_h = 26.0
            tag_y = ry + (rh - tag_h) / 2.0
            lane_header_rects.append((12.0, tag_y - 4.0, 14.0 + rail_tag_w + 4.0, tag_y + tag_h + 4.0))
            lane_svg_parts.append(
                f'<g class="lane-group" data-band-layer="{lv}">'
                f'<rect class="{band_cls}" x="8" y="{band_y:.1f}" width="{canvas_w - 16:.1f}" height="{band_h:.1f}" rx="12" />'
                f'<g class="lane-header" data-band-trigger="{lv}">'
                f'<title>{esc(hlbl)}</title>'
                f'<rect x="14" y="{tag_y:.1f}" width="{rail_tag_w:.1f}" height="{tag_h:.1f}" rx="6" '
                f'fill="var(--surface)" stroke="var(--border)" />'
                f'<text x="{14 + rail_tag_w / 2:.1f}" y="{tag_y + 17.0:.1f}" text-anchor="middle" '
                f'fill="var(--muted)" font-size="11.5" font-weight="600">{esc(short_hlbl)}</text>'
                f'</g></g>'
            )

    # Resolve PRD bindings (explicit + prd_items[].nodes + deterministic fallback)
    node_prds_map, edge_prds_list = resolve_prd_bindings(spec, coverage)

    # Identify newly created DDL tables so they stay hidden in Before phase
    new_ddl_nodes: set[str] = set()
    for n in spec.get("nodes", []):
        nid = n["id"]
        efiles = coverage.get("enriched_node_files", {}).get(nid, [])
        if _is_new_ddl_node(n, efiles):
            new_ddl_nodes.add(nid)

    # Render SVG edges split into L1 (base edges) and L2 (risk edges elevated above base edges)
    node_state_map = {n["id"]: n.get("state", "untouched") for n in spec.get("nodes", [])}
    edge_base_svg_parts: list[str] = []
    edge_risk_svg_parts: list[str] = []
    label_svg_parts: list[str] = []

    # Occupied rectangles for 2D label collision avoidance (nodes + swimlane headers + placed labels)
    occupied_rects: list[tuple[float, float, float, float]] = [
        (b["x"] - 6.0, b["y"] - 12.0, b["x"] + b["w"] + 6.0, b["y"] + b["h"] + 12.0)
        for b in boxes.values()
    ] + list(lane_header_rects)

    def _rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
        return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

    for eg in edge_geoms:
        e = eg["edge"]
        e_idx = int(eg.get("edge_idx", 0))
        st = e.get("state", "existing")
        is_risk = bool(e.get("risk", False))
        prds = ",".join(edge_prds_list[e_idx] if e_idx < len(edge_prds_list) else (e.get("prds") or []))
        src_id = e.get("from", "")
        dst_id = e.get("to", "")
        src_st = node_state_map.get(src_id, "untouched")
        dst_st = node_state_map.get(dst_id, "untouched")
        ep_has_added = (src_st == "added" or dst_st == "added" or src_id in new_ddl_nodes or dst_id in new_ddl_nodes)
        ep_has_removed = (src_st == "removed" or dst_st == "removed")

        # Visibility class ensures an edge never renders when either endpoint is hidden
        if ep_has_added and ep_has_removed:
            vis_cls = "only-bridge"
        elif st == "added" or ep_has_added:
            vis_cls = "only-after"
        elif st == "removed" or ep_has_removed:
            vis_cls = "only-before"
        else:
            vis_cls = ""

        classes = ["arch-edge"]
        if vis_cls:
            classes.append(vis_cls)
        marker = "url(#arrMuted)"
        if st == "removed":
            classes.append("edge-rem")
            marker = "url(#arrRed)"
        elif st == "added":
            classes.append("edge-add")
            if is_risk:
                classes.extend(["risk-edge", "edge-flowing"])
                marker = "url(#arrAmber)"
            else:
                classes.append("edge-flowing")
                marker = "url(#arrGreen)"
        elif st == "modified":
            classes.append("edge-mod")
            if is_risk:
                classes.extend(["risk-edge", "edge-flowing"])
                marker = "url(#arrAmber)"
        else:
            if is_risk:
                classes.append("risk-edge")

        edge_path_svg = (
            f'<path data-from="{esc(src_id)}" data-to="{esc(dst_id)}" data-prds="{esc(prds)}" '
            f'class="{" ".join(classes)}" d="{eg["d"]}" fill="none" stroke="var(--muted)" stroke-width="1.5" '
            f'marker-end="{marker}" />'
        )
        if is_risk:
            edge_risk_svg_parts.append(edge_path_svg)
        else:
            edge_base_svg_parts.append(edge_path_svg)

        lbl = (e.get("label") or "").strip()
        if lbl:
            lbl_cls = ["edge-label"]
            if vis_cls:
                lbl_cls.append(vis_cls)
            if is_risk:
                lbl_cls.append("pill-risk")
            est_w = max(72.0, min(192.0, estimate_text_px(lbl, 12.5, mono=False) + 22.0))
            cx = eg["lx"]
            if eg.get("corridor_x1") is not None and eg.get("corridor_x2") is not None:
                lo = eg["corridor_x1"] + est_w / 2.0 + 4.0
                hi = eg["corridor_x2"] - est_w / 2.0 - 4.0
                cx = (eg["corridor_x1"] + eg["corridor_x2"]) / 2.0 if lo > hi else max(lo, min(hi, cx))
            elif eg.get("label_dir") == "right":
                cx = eg["lx"] + est_w / 2.0
            elif eg.get("label_dir") == "left":
                cx = eg["lx"] - est_w / 2.0
            min_cx = est_w / 2.0 + 8.0
            max_cx = canvas_w - est_w / 2.0 - 8.0
            cx = max(min_cx, min(max_cx, cx))

            base_cy = eg["ly"]
            if eg.get("label_dir") == "below":
                cand_deltas = [(0.0, 0.0), (0.0, 26.0), (0.0, -26.0), (0.0, 52.0), (0.0, -52.0), (0.0, 78.0), (0.0, -78.0), (36.0, 26.0), (-36.0, 26.0)]
            else:
                cand_deltas = [(0.0, 0.0), (0.0, -26.0), (0.0, 26.0), (0.0, -52.0), (0.0, 52.0), (0.0, -78.0), (0.0, 78.0), (0.0, -104.0), (0.0, 104.0), (42.0, -26.0), (-42.0, -26.0), (42.0, 26.0), (-42.0, 26.0)]
            chosen_cx = cx
            chosen_cy = max(18.0, min(canvas_h - 16.0, base_cy))
            for dx, dy in cand_deltas:
                cand_cx = max(min_cx, min(max_cx, cx + dx))
                cand_cy = max(18.0, min(canvas_h - 16.0, base_cy + dy))
                cand_rect = (cand_cx - est_w / 2.0 - 2.0, cand_cy - 13.0, cand_cx + est_w / 2.0 + 2.0, cand_cy + 13.0)
                if not any(_rects_overlap(cand_rect, occ) for occ in occupied_rects):
                    chosen_cx = cand_cx
                    chosen_cy = cand_cy
                    occupied_rects.append(cand_rect)
                    break
            else:
                occupied_rects.append((chosen_cx - est_w / 2.0 - 2.0, chosen_cy - 13.0, chosen_cx + est_w / 2.0 + 2.0, chosen_cy + 13.0))

            lx = chosen_cx - est_w / 2.0
            ly = chosen_cy - 12.0
            stroke_c = "var(--amber)" if is_risk else ("var(--red)" if st == "removed" else "var(--border)")
            text_c = "var(--amber)" if is_risk else ("var(--red)" if st == "removed" else "var(--muted)")
            label_svg_parts.append(
                f'<g data-from="{esc(src_id)}" data-to="{esc(dst_id)}" data-prds="{esc(prds)}" class="{" ".join(lbl_cls)}">'
                f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{est_w:.1f}" height="24" rx="6" '
                f'fill="var(--surface)" stroke="{stroke_c}" stroke-width="1.1" />'
                f'<text x="{chosen_cx:.1f}" y="{chosen_cy + 4.5:.1f}" text-anchor="middle" '
                f'fill="{text_c}" font-size="12.5" font-weight="500">{esc(lbl)}</text></g>'
            )

    # Collect deterministic repository color index across nodes & files
    all_repos: list[str] = []
    node_repos_map: dict[str, list[str]] = {}
    for n in spec.get("nodes", []):
        nid = n["id"]
        n_repos: list[str] = []
        if n.get("repo"):
            r0 = str(n["repo"]).strip()
            if r0 and r0 not in n_repos:
                n_repos.append(r0)
        for r_item in n.get("repos") or []:
            ri = str(r_item).strip()
            if ri and ri not in n_repos:
                n_repos.append(ri)
        for f in coverage["enriched_node_files"].get(nid, []):
            fr = str(f.get("repo") or "").strip()
            if fr and fr not in n_repos:
                n_repos.append(fr)
        node_repos_map[nid] = n_repos
        for r in n_repos:
            if r not in all_repos:
                all_repos.append(r)
    for r in (coverage.get("repo_heads") or {}).keys():
        if r and r not in all_repos:
            all_repos.append(r)
    repo_color_idx: dict[str, int] = {r: idx % 6 for idx, r in enumerate(all_repos)}

    # Render SVG nodes split into L3 (anchor/guard nodes) and L4 (active changed nodes elevated with subtle shadow)
    node_anchor_svg_parts: list[str] = []
    node_active_svg_parts: list[str] = []
    node_info_map: dict[str, Any] = {}

    for n in spec.get("nodes", []):
        nid = n["id"]
        box = boxes[nid]
        x, y, w, h = box["x"], box["y"], box["w"], box["h"]
        st = n.get("state", "untouched")
        prds = ",".join(node_prds_map.get(nid, []))
        n_repos = node_repos_map.get(nid, [])
        repos_attr = ",".join(n_repos)

        classes = ["arch-node"]
        extra_style = ""
        stroke_dash = ""
        pill_html = ""

        if st == "removed":
            classes.extend(["only-before", "node-rem"])
            pill_html = (
                f'<g class="arch-pill pill-rem" style="opacity:0">'
                f'<rect x="{x + w / 2 - 44:.1f}" y="{y + h - 10:.1f}" width="88" height="20" rx="10" fill="var(--red)" />'
                f'<text x="{x + w / 2:.1f}" y="{y + h + 4:.1f}" text-anchor="middle" fill="var(--pill-fg)" font-size="12" font-weight="600">{esc(tr["pill_rem"])}</text></g>'
            )
        elif st == "added":
            classes.extend(["only-after", "node-add"])
            pill_html = (
                f'<g class="arch-pill pill-add" style="opacity:0">'
                f'<rect x="{x + w / 2 - 40:.1f}" y="{y + h - 10:.1f}" width="80" height="20" rx="10" fill="var(--green)" />'
                f'<text x="{x + w / 2:.1f}" y="{y + h + 4:.1f}" text-anchor="middle" fill="var(--pill-fg)" font-size="12" font-weight="600">{esc(tr["pill_add"])}</text></g>'
            )
        elif st == "modified":
            classes.append("node-mod")
            pill_html = (
                f'<g class="arch-pill pill-mod" style="opacity:0">'
                f'<rect x="{x + w / 2 - 42:.1f}" y="{y + h - 10:.1f}" width="84" height="20" rx="10" fill="var(--amber)" />'
                f'<text x="{x + w / 2:.1f}" y="{y + h + 4:.1f}" text-anchor="middle" fill="var(--pill-fg)" font-size="12" font-weight="600">{esc(tr["pill_mod"])}</text></g>'
            )
        elif st == "ddl":
            if nid in new_ddl_nodes:
                classes.extend(["only-after", "node-ddl"])
                pill_text = tr["pill_ddl_new"]
            else:
                classes.append("node-ddl")
                pill_text = tr["pill_ddl_mod"]
            pill_html = (
                f'<g class="arch-pill pill-ddl" style="opacity:0">'
                f'<rect x="{x + w / 2 - 48:.1f}" y="{y + h - 10:.1f}" width="96" height="20" rx="10" fill="var(--red)" />'
                f'<text x="{x + w / 2:.1f}" y="{y + h + 4:.1f}" text-anchor="middle" fill="var(--pill-fg)" font-size="12" font-weight="600">{esc(pill_text)}</text></g>'
            )
        elif st == "guard":
            classes.append("node-guard")
            extra_style = ' style="opacity:0.62"'
            stroke_dash = ' stroke-dasharray="4 4"'

        # Build inspector metadata for this node
        efiles = coverage["enriched_node_files"].get(nid, [])
        in_latest_rework = any(f.get("in_latest_rework") for f in efiles) or (nid in latest_history_nodes)
        has_rw_corner = bool(in_latest_rework and (rev["rework_id"] or rev["version"] != "v1"))
        # Place rework badge cleanly on the top-right shoulder (y - 9) so it never overlaps repo-tag or subtitle!
        role_text = fit_svg_text(n.get("role", st), max_px=w - 32.0, font_size=12.5, mono=False)
        name_text = fit_svg_text(n.get("name", nid), max_px=w - 32.0, font_size=14.5, mono=True)
        name_color = "var(--muted)" if st == "guard" else "var(--text)"
        rework_corner_html = ""
        if has_rw_corner:
            rw_text = rev["version"]
            rework_corner_html = (
                f'<g class="rw-tag">'
                f'<rect x="{x + w - 44:.1f}" y="{y - 9:.1f}" width="32" height="18" rx="5" '
                f'fill="var(--surface)" stroke="var(--primary)" stroke-width="1.15" />'
                f'<text x="{x + w - 28:.1f}" y="{y + 3.5:.1f}" text-anchor="middle" '
                f'fill="var(--primary)" font-size="11" font-weight="600" '
                f'font-family="ui-monospace, Menlo, Consolas, monospace">{esc(rw_text)}</text></g>'
            )

        # Top-left shoulder repository badge(s) straddling card top edge (y - 9)
        repo_badge_svg = ""
        if n_repos:
            cur_rx = x + 12.0
            max_rx = x + w - (50.0 if has_rw_corner else 12.0)
            r_parts: list[str] = []
            for r_idx, r_name in enumerate(n_repos):
                c_var = f"var(--repo-{repo_color_idx.get(r_name, 0)})"
                remaining = len(n_repos) - r_idx
                avail_px = max_rx - cur_rx - (remaining - 1) * 5.0
                per_badge_cap = max(62.0, avail_px / remaining) if remaining > 1 else min(160.0, avail_px)
                short_r = fit_svg_text(r_name, max_px=max(28.0, per_badge_cap - 22.0), font_size=11.0, mono=True)
                rw_pill = max(46.0, estimate_text_px(short_r, 11.0, mono=True) + 22.0)
                if cur_rx + rw_pill > max_rx and r_parts:
                    break
                r_parts.append(
                    f'<g class="repo-tag">'
                    f'<rect x="{cur_rx:.1f}" y="{y - 9:.1f}" width="{rw_pill:.1f}" height="18" rx="5" '
                    f'fill="var(--surface)" stroke="{c_var}" stroke-width="1.15" />'
                    f'<circle cx="{cur_rx + 8.5:.1f}" cy="{y:.1f}" r="3" fill="{c_var}" />'
                    f'<text x="{cur_rx + 15.5:.1f}" y="{y + 3.5:.1f}" fill="{c_var}" font-size="11" font-weight="600" '
                    f'font-family="ui-monospace, Menlo, Consolas, monospace">{esc(short_r)}</text></g>'
                )
                cur_rx += rw_pill + 5.0
            repo_badge_svg = "".join(r_parts)

        full_title_tip = n.get("name", nid)
        if n.get("role"):
            full_title_tip += f" — {n['role']}"
        if n_repos:
            full_title_tip += f" [{' / '.join(n_repos)}]"

        is_anchor = st in ("untouched", "guard")
        elev_attr = "" if is_anchor else ' filter="url(#cardElevation)"'
        node_svg = (
            f'<g data-node="{esc(nid)}" data-layer="{int(box["layer"])}" data-prds="{esc(prds)}" '
            f'data-repos="{esc(repos_attr)}" class="{" ".join(classes)}"{extra_style}>'
            f'<title>{esc(full_title_tip)}</title>'
            f'<rect class="card-bg" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="12" '
            f'fill="var(--surface)" stroke="var(--border)" stroke-width="1.5"{stroke_dash}{elev_attr} />'
            f'<text x="{x + 16:.1f}" y="{y + 28:.1f}" fill="var(--muted)" font-size="12.5">{esc(role_text)}</text>'
            f'<text x="{x + 16:.1f}" y="{y + 56:.1f}" fill="{name_color}" font-size="14.5" font-weight="600" '
            f'font-family="ui-monospace, Menlo, Consolas, monospace">{esc(name_text)}</text>'
            f'{repo_badge_svg}{rework_corner_html}{pill_html}</g>'
        )
        if is_anchor:
            node_anchor_svg_parts.append(node_svg)
        else:
            node_active_svg_parts.append(node_svg)

        total_add = sum((f["added"] or 0) for f in efiles)
        total_del = sum((f["deleted"] or 0) for f in efiles)
        delta_str = f"+{total_add} / -{total_del}" if (total_add or total_del) else n.get("delta", "")
        node_info_map[nid] = {
            "name": n.get("name", nid),
            "role": n.get("role", st),
            "state": st,
            "repos": n_repos,
            "delta": delta_str,
            "summary": n.get("summary", ""),
            "line_hint": n.get("line_hint", ""),
            "contract": n.get("contract", ""),
            "schema_delta": n.get("schema_delta", []),
            "in_latest_rework": in_latest_rework,
            "files": efiles,
        }

    # Build PRD pills & info map
    prd_pills_html = [f'<button type="button" data-prd="all" data-i18n="prd_all" class="pill active">{esc(tr["prd_all"])}</button>']
    prd_info_map: dict[str, Any] = {}
    for item in spec.get("prd_items", []):
        pid = item["id"]
        pst = item.get("status", "pass")
        dot_color = "var(--green)" if pst == "pass" else ("var(--amber)" if pst == "warn" else "var(--red)")
        prd_pills_html.append(
            f'<button type="button" data-prd="{esc(pid)}" class="pill">'
            f'<i class="pdot" style="background:{dot_color}"></i>{esc(item.get("label", pid))}</button>'
        )
        prd_info_map[pid] = {
            "label": item.get("label", pid),
            "status": pst,
            "requirement": item.get("requirement", ""),
            "actual": item.get("actual", ""),
            "verify": item.get("verify", ""),
        }

    # Coverage badge HTML
    if coverage["has_diff_summary"]:
        cov_ok = coverage["ok"]
        cov_cls = "cov-ok" if cov_ok else "cov-err"
        cov_label = (
            tr["cov_ok_fmt"].format(covered=coverage["covered_files"], total=coverage["total_files"])
            if cov_ok
            else tr["cov_err_fmt"].format(uncovered=len(coverage["uncovered"]), total=coverage["total_files"])
        )
        cov_badge_html = f'<button id="btnCoverage" type="button" class="cov-badge {cov_cls}">{esc(cov_label)}</button>'
    else:
        cov_badge_html = f'<span class="cov-badge cov-muted" data-i18n="cov_muted">{esc(tr["cov_muted"])}</span>'

    # Pre-deploy alerts HTML
    alerts = spec.get("pre_deploy_alerts") or []
    if alerts:
        items_html = "".join(
            f'<div class="alert-item"><span class="alert-tag">{esc(a.get("level", "ALERT").upper())}</span>'
            f'<span>{esc(a.get("text", ""))}</span></div>'
            for a in alerts
        )
        alerts_html = f'<section class="alert-bar">{items_html}</section>'
    else:
        alerts_html = ""

    # Phase buttons HTML
    phase_btns_html = "".join(
        f'<button type="button" data-set-phase="{esc(p["id"])}" class="phase-btn{" active" if i == 0 else ""}">{esc(p["label"])}</button>'
        for i, p in enumerate(phases)
    )

    stats_meta_parts = [spec.get("prd_id", "PRD")]
    if coverage["has_diff_summary"]:
        stats_meta_parts.append(
            tr["meta_files_fmt"].format(
                total=coverage["total_files"],
                ins=coverage["insertions"],
                dels=coverage["deletions"],
            )
        )
    raw_sub = (spec.get("subtitle") or "").strip()
    if raw_sub and not (
        coverage["has_diff_summary"]
        and ("文件" in raw_sub or "files" in raw_sub.lower())
        and ("+" in raw_sub or "行" in raw_sub or "lines" in raw_sub.lower())
    ):
        stats_meta_parts.append(raw_sub)
    meta_line = " · ".join(stats_meta_parts)

    default_insp_desc = (
        spec.get("default_hint")
        or spec.get("default_inspector_desc")
        or tr["insp_default_desc"]
    )

    # Version badge + optional rework history switcher
    rev_badge_text = rev["label"] + (f' @ {rev["head_ref"]}' if rev["head_ref"] else "")
    rev_badge_html = f'<span class="rev-badge">{esc(rev_badge_text)}</span>'

    top_filters_chunks: list[str] = []
    if len(rev["history"]) >= 2:
        rw_btns = [f'<button type="button" data-rw="all" data-i18n="rework_all" class="rw-pill active">{esc(tr["rework_all"])}</button>']
        for idx_h, h in enumerate(rev["history"]):
            h_ver = str(h.get("version", f"v{idx_h + 1}"))
            h_rid = str(h.get("rework_id", "")).strip()
            h_lbl = f"{h_ver} ({h_rid})" if h_rid else h_ver
            if idx_h == len(rev["history"]) - 1:
                h_lbl += tr["rework_current"]
            rw_btns.append(f'<button type="button" data-rw="{idx_h}" class="rw-pill">{esc(h_lbl)}</button>')
        top_filters_chunks.append(
            f'<span class="filter-group"><span class="pills-label" data-i18n="rework_label">{esc(tr["rework_label"])}</span>' + "".join(rw_btns) + "</span>"
        )

    if all_repos:
        r_btns: list[str] = []
        if len(all_repos) >= 2:
            r_btns.append(f'<button type="button" data-repo="all" data-i18n="repo_all" class="repo-pill active">{esc(tr["repo_all"])}</button>')
        for r_name in all_repos:
            c_var = f"var(--repo-{repo_color_idx[r_name]})"
            r_node_cnt = sum(1 for rs in node_repos_map.values() if r_name in rs)
            r_sha = (coverage.get("repo_heads") or {}).get(r_name, "")
            r_suffix = f" @{r_sha[:7]}" if r_sha else ""
            if len(all_repos) >= 2:
                r_btns.append(
                    f'<button type="button" data-repo="{esc(r_name)}" class="repo-pill">'
                    f'<i class="pdot" style="background:{c_var}"></i>{esc(r_name)}{esc(r_suffix)} ({r_node_cnt})</button>'
                )
            else:
                r_btns.append(
                    f'<span class="repo-pill static" style="border-color:{c_var};color:{c_var}">'
                    f'<i class="pdot" style="background:{c_var}"></i>{esc(r_name)}{esc(r_suffix)}</span>'
                )
        top_filters_chunks.append(
            f'<span class="filter-group"><span class="pills-label" data-i18n="repo_label">{esc(tr["repo_label"])}</span>' + "".join(r_btns) + "</span>"
        )

    meta_filters_html = ""
    if top_filters_chunks:
        meta_filters_html = (
            '<div class="pills">'
            + '<span class="filter-sep"></span>'.join(top_filters_chunks)
            + "</div>"
        )

    eff_alt_href = (alt_lang_href or str(spec.get("alt_lang_href") or "")).strip()
    eff_gallery_href = (gallery_href or str(spec.get("gallery_href") or "")).strip()
    gallery_btn_html = (
        f'<a class="btn nav-link" href="{esc(eff_gallery_href)}" title="{esc(tr["gallery_title"])}">{esc(tr["gallery_label"])}</a>'
        if eff_gallery_href
        else ""
    )
    if eff_alt_href:
        lang_btn_html = (
            f'<a id="btnLangLink" class="btn nav-link lang-btn" href="{esc(eff_alt_href)}" '
            f'title="{esc(tr["btn_lang_title"])}">{esc(tr["btn_lang_switch"])}</a>'
        )
    else:
        lang_btn_html = (
            f'<button id="btnLang" type="button" class="btn lang-btn" '
            f'title="{esc(tr["btn_lang_title"])}">{esc(tr["btn_lang_switch"])}</button>'
        )

    payload_js = json.dumps(
        {
            "lang": eff_lang,
            "i18n": I18N,
            "phases": phases,
            "phases_i18n": phases_i18n,
            "nodes": node_info_map,
            "prds": prd_info_map,
            "repos": repo_color_idx,
            "revision": rev,
            "coverage": {
                "has_diff_summary": coverage["has_diff_summary"],
                "total": coverage["total_files"],
                "covered": coverage["covered_files"],
                "ok": coverage["ok"],
                "uncovered": coverage["uncovered"],
                "muted_groups": coverage["muted_groups"],
            },
        },
        ensure_ascii=False,
    ).replace("</script>", "<\\/script>")

    return f"""<!DOCTYPE html>
<html lang="{esc(tr["html_lang"])}" data-theme="dark" data-lang="{esc(eff_lang)}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>[{esc(rev["label"])}] {esc(spec.get("title", spec.get("prd_id", tr["default_title"])))}</title>
  <style>
    * {{ box-sizing: border-box; }}

    html[data-theme="dark"] {{
      --bg: #0b0d11;
      --surface: #12151c;
      --surface-soft: #171b24;
      --border: #2a303d;
      --border-soft: #1f2430;
      --text: #e6ebf2;
      --muted: #8b95a7;
      --dot: rgba(255, 255, 255, 0.08);
      --primary: #58a6ff;
      --primary-bg: rgba(88, 166, 255, 0.14);
      --primary-fg: #0b0d11;
      --green: #3fb950;
      --green-bg: rgba(63, 185, 80, 0.16);
      --amber: #e3a23a;
      --amber-bg: rgba(227, 162, 58, 0.16);
      --red: #f85149;
      --red-bg: rgba(248, 81, 73, 0.15);
      --pill-fg: #0b0d11;
      --repo-0: #58a6ff;
      --repo-1: #bc8cff;
      --repo-2: #39c5cf;
      --repo-3: #f0883e;
      --repo-4: #f778ba;
      --repo-5: #7ee787;
    }}

    html[data-theme="light"] {{
      --bg: #f6f8fa;
      --surface: #ffffff;
      --surface-soft: #f0f3f7;
      --border: #d0d7de;
      --border-soft: #e4e8ee;
      --text: #1f2328;
      --muted: #656d76;
      --dot: rgba(31, 35, 40, 0.09);
      --primary: #0969da;
      --primary-bg: rgba(9, 105, 218, 0.11);
      --primary-fg: #ffffff;
      --green: #1a7f37;
      --green-bg: rgba(26, 127, 55, 0.12);
      --amber: #b06c00;
      --amber-bg: rgba(176, 108, 0, 0.12);
      --red: #cf222e;
      --red-bg: rgba(207, 34, 46, 0.12);
      --pill-fg: #ffffff;
      --repo-0: #0969da;
      --repo-1: #8250df;
      --repo-2: #0d7490;
      --repo-3: #bc4c00;
      --repo-4: #bf3989;
      --repo-5: #1a7f37;
    }}

    body {{
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      font-size: 14px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }}

    .wrap {{
      max-width: 1480px;
      margin: 0 auto;
      padding: 18px 20px 26px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .topbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}

    .meta {{
      font-size: 12px;
      color: var(--muted);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}

    h1 {{
      margin: 4px 0 0;
      font-size: 18px;
      font-weight: 600;
      letter-spacing: -0.01em;
    }}

    .controls {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 7px;
    }}

    button {{
      font-family: inherit;
      font-size: 12px;
      cursor: pointer;
      transition: all 0.15s ease;
    }}

    .btn {{
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-weight: 500;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 12px;
    }}
    .btn:hover {{ border-color: var(--primary); }}
    .lang-btn {{
      border-color: var(--primary);
      background: var(--primary-bg);
      color: var(--primary);
      font-weight: 600;
    }}
    .btn.holding {{
      background: var(--amber-bg);
      border-color: var(--amber);
      color: var(--amber);
    }}

    .cov-badge {{
      padding: 2px 9px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
    }}
    .cov-ok {{
      background: var(--green-bg);
      border-color: var(--green);
      color: var(--green);
    }}
    .cov-err {{
      background: var(--red-bg);
      border-color: var(--red);
      color: var(--red);
    }}
    .rev-badge {{
      padding: 2px 9px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      border: 1px solid var(--primary);
      background: var(--primary-bg);
      color: var(--primary);
      font-family: ui-monospace, Menlo, Consolas, monospace;
    }}
    .rw-pill {{
      padding: 3px 10px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      font-family: ui-monospace, Menlo, Consolas, monospace;
    }}
    .rw-pill.active {{
      background: var(--primary-bg);
      border-color: var(--primary);
      color: var(--primary);
      font-weight: 600;
    }}
    .repo-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 10px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-size: 12px;
    }}
    .repo-pill.active {{
      background: var(--primary-bg);
      border-color: var(--primary);
      color: var(--primary);
      font-weight: 600;
    }}
    .repo-pill.static {{ cursor: default; font-weight: 600; }}
    .file-chip .frepo {{
      padding: 0 5px;
      border-radius: 4px;
      border: 1px solid currentColor;
      font-size: 11px;
      font-weight: 600;
      opacity: 0.92;
    }}

    .seg {{
      display: inline-flex;
      padding: 2px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
    }}
    .seg button {{
      padding: 5px 9px;
      border: none;
      border-radius: 6px;
      background: transparent;
      color: var(--muted);
      font-weight: 500;
    }}
    .seg button.active {{
      background: var(--primary);
      color: var(--primary-fg);
    }}

    .pills {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      font-size: 12px;
    }}
    .filter-group {{
      display: inline-flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }}
    .filter-sep {{
      width: 1px;
      height: 16px;
      background: var(--border);
      margin: 0 4px;
    }}
    .pills-label {{ color: var(--muted); margin-right: 2px; }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 11px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
    }}
    .pill.active {{
      background: var(--primary);
      border-color: var(--primary);
      color: var(--primary-fg);
      font-weight: 500;
    }}
    .pdot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      display: inline-block;
    }}

    .stage-box {{
      border: 1px solid var(--border);
      border-radius: 14px;
      overflow: hidden;
      background-color: var(--bg);
      background-image: radial-gradient(var(--dot) 1.1px, transparent 1.1px);
      background-size: 20px 20px;
    }}

    .stage-header {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 10px 16px;
      border-bottom: 1px solid var(--border-soft);
      background: var(--surface);
      font-size: 12px;
    }}

    .phase-info {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}
    .dot {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      display: inline-block;
    }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      color: var(--muted);
    }}
    .legend span {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }}

    .svg-scroll {{
      width: 100%;
      overflow-x: auto;
      padding: 16px 18px 14px;
      cursor: grab;
      scrollbar-width: thin;
      scrollbar-color: var(--border) transparent;
    }}
    .svg-scroll::-webkit-scrollbar {{ height: 7px; }}
    .svg-scroll::-webkit-scrollbar-track {{ background: transparent; }}
    .svg-scroll::-webkit-scrollbar-thumb {{
      background: var(--border);
      border-radius: 999px;
    }}
    .svg-scroll.dragging {{ cursor: grabbing; }}
    svg#archSvg {{
      width: {canvas_w:.0f}px;
      max-width: none;
      height: auto;
      display: block;
      margin: 0 auto;
      user-select: none;
      transition: width 0.2s ease;
    }}
    svg#archSvg.fit-mode {{
      width: 100%;
      min-width: 0;
    }}
    .zoom-bar {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      margin-left: 6px;
    }}
    .zoom-bar button {{
      padding: 2px 7px;
      border-radius: 5px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-size: 12px;
    }}
    .zoom-bar button:hover {{ border-color: var(--primary); }}

    .timeline-track {{
      height: 3px;
      background: var(--border-soft);
      width: 100%;
    }}
    .timeline-fill {{
      height: 100%;
      background: var(--primary);
      width: 0%;
      transition: width 0.35s ease;
    }}

    /* Smooth SVG Animations */
    .arch-node {{
      cursor: pointer;
      transition: opacity 0.6s cubic-bezier(0.22, 1, 0.36, 1), transform 0.6s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .arch-node rect.card-bg {{
      transition: fill 0.45s ease, stroke 0.45s ease, stroke-width 0.35s ease;
    }}
    .arch-edge {{
      transition: opacity 0.6s ease, stroke 0.45s ease, stroke-width 0.35s ease;
    }}
    .arch-pill, .edge-label {{
      transition: opacity 0.4s ease;
    }}

    @keyframes dashFlow {{
      to {{ stroke-dashoffset: -24; }}
    }}
    .edge-flowing {{
      stroke-dasharray: 6 6;
      animation: dashFlow 0.9s linear infinite;
    }}

    /* Phase 0: Before */
    svg[data-phase="before"] .only-after,
    svg[data-phase="before"] .only-bridge {{
      opacity: 0;
      pointer-events: none;
    }}
    svg[data-phase="before"] .node-add {{
      transform: translateY(10px);
    }}

    /* Phase: Removed (red dashed, video-style!) */
    svg[data-phase="diff-rem"] .only-after,
    svg[data-phase="diff-rem"] .only-bridge {{
      opacity: 0;
      pointer-events: none;
    }}
    svg[data-phase="diff-rem"] .node-rem rect.card-bg {{
      fill: var(--red-bg);
      stroke: var(--red);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-phase="diff-rem"] .edge-rem {{
      stroke: var(--red) !important;
      stroke-width: 2.2;
      stroke-dasharray: 6 4;
    }}
    svg[data-phase="diff-rem"] .pill-rem {{ opacity: 1 !important; }}

    /* Phase: Modified / DDL */
    svg[data-phase="diff-mod"] .only-before {{
      opacity: 0;
      pointer-events: none;
    }}
    svg[data-phase="diff-mod"] .only-after,
    svg[data-phase="diff-mod"] .only-bridge {{
      opacity: 0;
      pointer-events: none;
    }}
    svg[data-phase="diff-mod"] .node-mod rect.card-bg {{
      fill: var(--amber-bg);
      stroke: var(--amber);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-phase="diff-mod"] .node-ddl rect.card-bg {{
      fill: var(--red-bg);
      stroke: var(--red);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-phase="diff-mod"] .edge-mod {{
      stroke: var(--amber) !important;
      stroke-width: 2.1;
    }}
    svg[data-phase="diff-mod"] .pill-mod,
    svg[data-phase="diff-mod"] .pill-ddl {{ opacity: 1 !important; }}

    /* Phase: Added */
    svg[data-phase="diff-add"] .only-before,
    svg[data-phase="diff-add"] .only-bridge {{
      opacity: 0;
      pointer-events: none;
    }}
    svg[data-phase="diff-add"] .only-after {{ opacity: 1; }}
    svg[data-phase="diff-add"] .node-add {{ transform: translateY(0); }}
    svg[data-phase="diff-add"] .node-add rect.card-bg {{
      fill: var(--green-bg);
      stroke: var(--green);
      stroke-width: 2;
    }}
    svg[data-phase="diff-add"] .edge-add {{
      stroke: var(--green) !important;
      stroke-width: 2.2;
    }}
    svg[data-phase="diff-add"] .pill-add {{ opacity: 1 !important; }}
    svg[data-phase="diff-add"] .node-mod rect.card-bg {{
      fill: var(--amber-bg);
      stroke: var(--amber);
      stroke-width: 1.5;
    }}
    svg[data-phase="diff-add"] .node-ddl rect.card-bg {{
      fill: var(--red-bg);
      stroke: var(--red);
      stroke-width: 1.8;
    }}
    svg[data-phase="diff-add"] .node-ddl.only-after .pill-ddl {{ opacity: 1 !important; }}

    /* Phase: After settled */
    svg[data-phase="after"] .only-before,
    svg[data-phase="after"] .only-bridge {{
      opacity: 0;
      pointer-events: none;
    }}
    svg[data-phase="after"] .only-after {{ opacity: 1; }}
    svg[data-phase="after"] .node-add {{ transform: translateY(0); }}
    svg[data-phase="after"] .risk-edge {{ stroke: var(--amber) !important; }}
    svg[data-phase="after"] .pill-risk {{ opacity: 1 !important; }}
    svg[data-phase="after"] .pill-ddl {{ opacity: 0.9 !important; }}

    /* Migration Mode: Dual-write (both old & new visible) -> Cutover (red remove + amber switch) */
    svg[data-anim="migration"][data-phase="diff-add"] .only-before,
    svg[data-anim="migration"][data-phase="diff-add"] .only-bridge {{
      opacity: 0.78;
      pointer-events: auto;
    }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .only-before,
    svg[data-anim="migration"][data-phase="diff-cutover"] .only-bridge {{
      opacity: 1;
      pointer-events: auto;
    }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .only-after {{ opacity: 1; }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .node-add {{ transform: translateY(0); }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .node-rem rect.card-bg {{
      fill: var(--red-bg);
      stroke: var(--red);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .edge-rem {{
      stroke: var(--red) !important;
      stroke-width: 2.2;
      stroke-dasharray: 6 4;
    }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .node-mod rect.card-bg {{
      fill: var(--amber-bg);
      stroke: var(--amber);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .node-ddl rect.card-bg {{
      fill: var(--red-bg);
      stroke: var(--red);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .edge-mod,
    svg[data-anim="migration"][data-phase="diff-cutover"] .risk-edge {{
      stroke: var(--amber) !important;
      stroke-width: 2.1;
    }}
    svg[data-anim="migration"][data-phase="diff-cutover"] .pill-rem,
    svg[data-anim="migration"][data-phase="diff-cutover"] .pill-mod,
    svg[data-anim="migration"][data-phase="diff-cutover"] .pill-ddl,
    svg[data-anim="migration"][data-phase="diff-cutover"] .pill-risk {{ opacity: 1 !important; }}

    /* Lineage Mode: Pure Data Warehouse Modeling (DDL -> Lineage & Metric Impact -> Settled) */
    svg[data-anim="lineage"][data-phase="diff-ddl"] .only-after {{ opacity: 1; }}
    svg[data-anim="lineage"][data-phase="diff-ddl"] .node-add {{ transform: translateY(0); }}
    svg[data-anim="lineage"][data-phase="diff-ddl"] .node-add rect.card-bg {{
      fill: var(--green-bg);
      stroke: var(--green);
      stroke-width: 2;
    }}
    svg[data-anim="lineage"][data-phase="diff-ddl"] .node-ddl rect.card-bg,
    svg[data-anim="lineage"][data-phase="diff-ddl"] .node-rem rect.card-bg {{
      fill: var(--red-bg);
      stroke: var(--red);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-anim="lineage"][data-phase="diff-ddl"] .edge-add {{
      stroke: var(--green) !important;
      stroke-width: 2.1;
    }}
    svg[data-anim="lineage"][data-phase="diff-ddl"] .pill-add,
    svg[data-anim="lineage"][data-phase="diff-ddl"] .pill-ddl,
    svg[data-anim="lineage"][data-phase="diff-ddl"] .pill-rem {{ opacity: 1 !important; }}

    svg[data-anim="lineage"][data-phase="diff-impact"] .only-before {{
      opacity: 0;
      pointer-events: none;
    }}
    svg[data-anim="lineage"][data-phase="diff-impact"] .only-after {{ opacity: 1; }}
    svg[data-anim="lineage"][data-phase="diff-impact"] .node-add {{ transform: translateY(0); }}
    svg[data-anim="lineage"][data-phase="diff-impact"] .node-ddl rect.card-bg {{
      fill: var(--red-bg);
      stroke: var(--red);
      stroke-width: 1.5;
    }}
    svg[data-anim="lineage"][data-phase="diff-impact"] .node-mod rect.card-bg {{
      fill: var(--amber-bg);
      stroke: var(--amber);
      stroke-width: 2;
      stroke-dasharray: 6 4;
    }}
    svg[data-anim="lineage"][data-phase="diff-impact"] .edge-mod,
    svg[data-anim="lineage"][data-phase="diff-impact"] .risk-edge {{
      stroke: var(--amber) !important;
      stroke-width: 2.3;
    }}
    svg[data-anim="lineage"][data-phase="diff-impact"] .pill-mod,
    svg[data-anim="lineage"][data-phase="diff-impact"] .pill-ddl,
    svg[data-anim="lineage"][data-phase="diff-impact"] .pill-risk {{ opacity: 1 !important; }}

    /* Schema Delta & Contract Chips (Data Warehouse Modeling) */
    .contract-line {{
      display: none;
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-size: 12px;
      color: var(--primary);
      background: var(--primary-bg);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 4px 10px;
    }}
    .contract-line.show {{ display: inline-block; }}
    .schema-chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .schema-chip {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 9px;
      border-radius: 6px;
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-size: 12px;
      border: 1px solid var(--border);
      background: var(--bg);
    }}
    .schema-chip.op-add {{
      border-color: var(--green);
      background: var(--green-bg);
      color: var(--green);
    }}
    .schema-chip.op-del {{
      border-color: var(--red);
      background: var(--red-bg);
      color: var(--red);
    }}
    .schema-chip.op-mod {{
      border-color: var(--amber);
      background: var(--amber-bg);
      color: var(--amber);
    }}
    .schema-chip .snote {{
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif;
      opacity: 0.88;
    }}

    /* Semantic SVG Layer Hierarchy & Swimlanes */
    .layer-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 7px 16px;
      border-bottom: 1px solid var(--border-soft);
      background: var(--bg);
      font-size: 11.5px;
      color: var(--muted);
    }}
    .layer-bar-left {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }}
    .layer-toggle {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 9px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 11.5px;
      cursor: pointer;
      transition: opacity 0.16s ease, border-color 0.16s ease, background 0.16s ease;
    }}
    .layer-toggle .ztag {{
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-size: 10.5px;
      color: var(--muted);
    }}
    .layer-toggle.active {{
      border-color: var(--primary);
      background: var(--primary-bg);
    }}
    .layer-toggle:not(.active) {{
      opacity: 0.48;
      text-decoration: line-through;
    }}
    .layer-focus-btn {{
      display: none;
      padding: 3px 10px;
      border-radius: 999px;
      border: 1px solid var(--primary);
      background: var(--primary-bg);
      color: var(--primary);
      font-size: 11.5px;
      cursor: pointer;
    }}
    .layer-focus-btn.show {{ display: inline-flex; align-items: center; gap: 4px; }}
    .swimlane-band {{
      fill: rgba(148, 163, 184, 0.045);
      stroke: var(--border-soft);
      stroke-width: 1;
      stroke-dasharray: 4 4;
      transition: fill 0.2s ease, stroke 0.2s ease, opacity 0.2s ease;
    }}
    .swimlane-band.band-alt {{
      fill: rgba(148, 163, 184, 0.085);
    }}
    [data-theme="light"] .swimlane-band {{
      fill: rgba(15, 23, 42, 0.025);
    }}
    [data-theme="light"] .swimlane-band.band-alt {{
      fill: rgba(15, 23, 42, 0.052);
    }}
    .lane-header {{ cursor: pointer; }}
    .lane-header:hover rect {{ stroke: var(--primary); }}
    .lane-group.band-focused .swimlane-band {{
      fill: var(--primary-bg);
      stroke: var(--primary);
      stroke-dasharray: none;
    }}
    .lane-group.band-focused .lane-header rect {{
      stroke: var(--primary);
      stroke-width: 1.5;
    }}
    .lane-group.band-focused .lane-header text {{ fill: var(--primary); }}

    /* Layer visibility toggles */
    svg[data-hide-bands="true"] #layer-bands {{ display: none; }}
    svg[data-hide-edges-base="true"] #layer-edges-base {{ display: none; }}
    svg[data-hide-edges-risk="true"] #layer-edges-risk {{ display: none; }}
    svg[data-hide-nodes-anchor="true"] #layer-nodes-anchor {{ display: none; }}
    svg[data-hide-annotations="true"] #layer-annotations {{ display: none; }}

    /* Neighborhood / Band Focus Elevation Layer */
    svg[data-focus-active="true"] .arch-node,
    svg[data-focus-active="true"] .arch-edge,
    svg[data-focus-active="true"] .edge-label {{
      opacity: 0.14;
    }}
    svg[data-focus-active="true"] .focus-hit {{ opacity: 1 !important; }}
    svg[data-focus-active="true"] .arch-edge.focus-hit {{
      stroke: var(--primary) !important;
      stroke-width: 2.2 !important;
    }}
    svg[data-focus-active="true"] .arch-edge.risk-edge.focus-hit {{
      stroke: var(--amber) !important;
    }}

    /* PRD Filter Spotlight */
    svg[data-prd-active="true"] .arch-node,
    svg[data-prd-active="true"] .arch-edge,
    svg[data-prd-active="true"] .edge-label {{
      opacity: 0.14;
    }}
    svg[data-prd-active="true"] .prd-match {{ opacity: 1 !important; }}
    svg[data-prd-active="true"] .arch-node.prd-match rect.card-bg {{
      stroke: var(--primary) !important;
      stroke-width: 2.1 !important;
    }}
    svg[data-prd-active="true"] .arch-edge.prd-match {{
      stroke: var(--primary) !important;
      stroke-width: 2.2 !important;
    }}

    .selected-node rect.card-bg {{
      stroke: var(--primary) !important;
      stroke-width: 2.5 !important;
    }}

    /* Pre-deploy red-light strip */
    .alert-bar {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      padding: 10px 14px;
      border-radius: 10px;
      border: 1px solid var(--red);
      background: var(--red-bg);
      font-size: 12px;
    }}
    .alert-item {{
      display: flex;
      align-items: baseline;
      gap: 8px;
      color: var(--text);
    }}
    .alert-tag {{
      padding: 1px 6px;
      border-radius: 4px;
      background: var(--red);
      color: var(--pill-fg);
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-weight: 700;
      flex-shrink: 0;
    }}

    /* Bottom Inspector Strip */
    .inspector {{
      border: 1px solid var(--border);
      border-radius: 12px;
      background: var(--surface);
      padding: 12px 16px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      font-size: 12px;
    }}
    .insp-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .insp-left {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}
    .insp-tag {{
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid var(--border);
      color: var(--muted);
    }}
    .insp-desc {{
      margin: 0;
      color: var(--muted);
      line-height: 1.55;
    }}
    .file-chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .file-chip {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 9px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--primary);
      text-decoration: none;
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-size: 12px;
    }}
    .file-chip:hover {{ border-color: var(--primary); }}
    .file-chip .fstat {{ color: var(--muted); }}

    .cov-drawer {{
      display: none;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface);
      padding: 12px 16px;
      font-size: 12px;
      flex-direction: column;
      gap: 8px;
    }}
    .cov-drawer.open {{ display: flex; }}
    .cov-list {{
      font-family: ui-monospace, Menlo, Consolas, monospace;
      color: var(--muted);
      line-height: 1.65;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <div>
        <div class="meta">
          {rev_badge_html}
          <span>{esc(meta_line)}</span>
          {cov_badge_html}
        </div>
        <h1>{esc(spec.get("title", tr["default_title"]))}</h1>
      </div>
      <div class="controls">
        {gallery_btn_html}
        <button id="btnHoldBefore" type="button" class="btn" title="{esc(tr["btn_hold_before_title"])}" data-i18n="btn_hold_before">{esc(tr["btn_hold_before"])}</button>
        <button id="btnPlay" type="button" class="btn">{esc(tr["btn_pause"])}</button>
        <div class="seg">{phase_btns_html}</div>
        {lang_btn_html}
        <button id="btnTheme" type="button" class="btn">☀️</button>
      </div>
    </header>

    <section id="covDrawer" class="cov-drawer"></section>

    {meta_filters_html}

    <div class="pills">
      <span class="pills-label" data-i18n="prd_mapping">{esc(tr["prd_mapping"])}</span>
      {"".join(prd_pills_html)}
    </div>

    <section class="stage-box">
      <div class="stage-header">
        <div class="phase-info">
          <span id="phaseDot" class="dot" style="background: var(--muted)"></span>
          <strong id="phaseTitle"></strong>
          <span id="phaseSub" style="color: var(--muted)"></span>
        </div>
        <div class="legend">
          <span><i class="dot" style="background: var(--red)"></i><em style="font-style:normal" data-i18n="legend_rem_ddl">{esc(tr["legend_rem_ddl"])}</em></span>
          <span><i class="dot" style="background: var(--amber)"></i><em style="font-style:normal" data-i18n="legend_mod_risk">{esc(tr["legend_mod_risk"])}</em></span>
          <span><i class="dot" style="background: var(--green)"></i><em style="font-style:normal" data-i18n="legend_add">{esc(tr["legend_add"])}</em></span>
          <span><i class="dot" style="background: var(--muted)"></i><em style="font-style:normal" data-i18n="legend_untouched">{esc(tr["legend_untouched"])}</em></span>
          <span class="zoom-bar">
            <button id="btnZoomOut" type="button" title="{esc(tr["zoom_out_title"])}">−</button>
            <button id="btnZoomReset" type="button" title="{esc(tr["zoom_reset_title"])}">100%</button>
            <button id="btnZoomIn" type="button" title="{esc(tr["zoom_in_title"])}">+</button>
            <button id="btnZoomFit" type="button" title="{esc(tr["zoom_fit_title"])}" data-i18n="zoom_fit">{esc(tr["zoom_fit"])}</button>
          </span>
        </div>
      </div>

      <div class="layer-bar">
        <div class="layer-bar-left">
          <span class="pills-label" data-i18n="layer_label">{esc(tr["layer_label"])}</span>
          <button type="button" class="layer-toggle active" data-layer-toggle="bands" title="{esc(tr["l0_title"])}"><span class="ztag">L0</span><span data-i18n="l0_name">{esc(tr["l0_name"])}</span></button>
          <button type="button" class="layer-toggle active" data-layer-toggle="edges-base" title="{esc(tr["l1_title"])}"><span class="ztag">L1</span><span data-i18n="l1_name">{esc(tr["l1_name"])}</span></button>
          <button type="button" class="layer-toggle active" data-layer-toggle="edges-risk" title="{esc(tr["l2_title"])}"><span class="ztag">L2</span><span data-i18n="l2_name">{esc(tr["l2_name"])}</span></button>
          <button type="button" class="layer-toggle active" data-layer-toggle="nodes-anchor" title="{esc(tr["l3_title"])}"><span class="ztag">L3</span><span data-i18n="l3_name">{esc(tr["l3_name"])}</span></button>
          <button type="button" class="layer-toggle active" data-layer-toggle="annotations" title="{esc(tr["l5_title"])}"><span class="ztag">L5</span><span data-i18n="l5_name">{esc(tr["l5_name"])}</span></button>
        </div>
        <button id="btnClearFocus" type="button" class="layer-focus-btn" title="{esc(tr["btn_clear_focus_title"])}" data-i18n="btn_clear_focus">{esc(tr["btn_clear_focus"])}</button>
      </div>

      <div class="svg-scroll">
        <svg id="archSvg" viewBox="0 0 {canvas_w:.0f} {canvas_h:.0f}" data-phase="before" data-anim="{esc(anim_mode)}" data-prd-active="false" data-focus-active="false">
          <defs>
            <filter id="cardElevation" x="-8%" y="-10%" width="116%" height="128%">
              <feDropShadow dx="0" dy="3" stdDeviation="3.2" flood-color="#000000" flood-opacity="0.22" />
            </filter>
            <marker id="arrMuted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="var(--muted)" />
            </marker>
            <marker id="arrGreen" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="var(--green)" />
            </marker>
            <marker id="arrAmber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="var(--amber)" />
            </marker>
            <marker id="arrRed" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="var(--red)" />
            </marker>
          </defs>
          <g id="layer-bands" data-layer="bands">{"".join(lane_svg_parts)}</g>
          <g id="layer-edges-base" data-layer="edges-base">{"".join(edge_base_svg_parts)}</g>
          <g id="layer-edges-risk" data-layer="edges-risk">{"".join(edge_risk_svg_parts)}</g>
          <g id="layer-nodes-anchor" data-layer="nodes-anchor">{"".join(node_anchor_svg_parts)}</g>
          <g id="layer-nodes-active" data-layer="nodes-active">{"".join(node_active_svg_parts)}</g>
          <g id="layer-annotations" data-layer="annotations">{"".join(label_svg_parts)}</g>
        </svg>
      </div>
      <div class="timeline-track"><div id="timelineFill" class="timeline-fill"></div></div>
    </section>

    {alerts_html}

    <footer id="inspector" class="inspector">
      <div class="insp-head">
        <div class="insp-left">
          <strong id="inspTitle" data-i18n="insp_default_title">{esc(tr["insp_default_title"])}</strong>
          <span id="inspTag" class="insp-tag">{esc(layout_mode)} auto-layout</span>
        </div>
        <span id="inspRight" class="meta"></span>
      </div>
      <p id="inspDesc" class="insp-desc">{esc(default_insp_desc)}</p>
      <div id="inspContract" class="contract-line"></div>
      <div id="inspSchema" class="schema-chips"></div>
      <div id="inspFiles" class="file-chips"></div>
    </footer>
  </div>

  <script>
    const DATA = {payload_js};
    let curLang = DATA.lang || 'zh';
    let PHASES = (DATA.phases_i18n && DATA.phases_i18n[curLang]) || DATA.phases;
    function T(k) {{ return (DATA.i18n && DATA.i18n[curLang] && DATA.i18n[curLang][k]) || k; }}
    const svg = document.getElementById('archSvg');
    const svgScroll = document.querySelector('.svg-scroll');
    const BASE_W = {canvas_w:.0f};
    let zoomScale = 1.0;

    function applyZoom(scale) {{
      zoomScale = Math.max(0.55, Math.min(1.6, scale));
      svg.classList.remove('fit-mode');
      svg.style.width = Math.round(BASE_W * zoomScale) + 'px';
      document.getElementById('btnZoomReset').textContent = Math.round(zoomScale * 100) + '%';
    }}
    function initViewport() {{
      const avail = Math.max(320, svgScroll.clientWidth - 36);
      if (avail >= BASE_W) {{
        applyZoom(1.0);
      }} else {{
        const smart = Math.max(0.76, Math.min(1.0, avail / BASE_W));
        applyZoom(smart);
      }}
      svgScroll.scrollLeft = 0;
    }}
    document.getElementById('btnZoomOut').addEventListener('click', () => applyZoom(zoomScale - 0.15));
    document.getElementById('btnZoomIn').addEventListener('click', () => applyZoom(zoomScale + 0.15));
    document.getElementById('btnZoomReset').addEventListener('click', () => applyZoom(1.0));
    document.getElementById('btnZoomFit').addEventListener('click', () => {{
      svg.style.width = '';
      svg.classList.add('fit-mode');
      document.getElementById('btnZoomReset').textContent = T('zoom_fit');
    }});
    svgScroll.addEventListener('dblclick', (e) => {{
      if (e.target.closest('.arch-node')) return;
      if (svg.classList.contains('fit-mode')) {{
        applyZoom(1.0);
      }} else {{
        svg.style.width = '';
        svg.classList.add('fit-mode');
        document.getElementById('btnZoomReset').textContent = T('zoom_fit');
      }}
    }});

    // Drag-to-pan horizontally when canvas exceeds viewport
    let panDown = false, panStartX = 0, panScrollLeft = 0;
    svgScroll.addEventListener('mousedown', (e) => {{
      if (e.target.closest('.arch-node')) return;
      panDown = true;
      svgScroll.classList.add('dragging');
      panStartX = e.pageX - svgScroll.offsetLeft;
      panScrollLeft = svgScroll.scrollLeft;
    }});
    window.addEventListener('mouseup', () => {{ panDown = false; svgScroll.classList.remove('dragging'); }});
    svgScroll.addEventListener('mousemove', (e) => {{
      if (!panDown) return;
      e.preventDefault();
      const x = e.pageX - svgScroll.offsetLeft;
      svgScroll.scrollLeft = panScrollLeft - (x - panStartX);
    }});

    let phaseIdx = 0;
    let playing = true;
    let timer = null;
    let savedBeforeHold = null;

    function escHtml(s) {{
      return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }}

    function applyPhase(idx) {{
      phaseIdx = idx;
      const p = PHASES[idx];
      svg.setAttribute('data-phase', p.id);
      document.getElementById('phaseDot').style.background = p.dot;
      document.getElementById('phaseTitle').textContent = p.title;
      document.getElementById('phaseSub').textContent = p.sub;
      document.querySelectorAll('.phase-btn').forEach(btn => {{
        btn.classList.toggle('active', btn.dataset.setPhase === p.id);
      }});
      const pct = PHASES.length > 1 ? Math.round((idx / (PHASES.length - 1)) * 100) : 100;
      document.getElementById('timelineFill').style.width = pct + '%';
    }}

    function scheduleNext() {{
      clearTimeout(timer);
      if (!playing) return;
      timer = setTimeout(() => {{
        applyPhase((phaseIdx + 1) % PHASES.length);
        scheduleNext();
      }}, PHASES[phaseIdx].dur);
    }}

    function setPlaying(val) {{
      playing = val;
      document.getElementById('btnPlay').textContent = playing ? T('btn_pause') : T('btn_play');
      if (playing) scheduleNext();
      else clearTimeout(timer);
    }}

    document.getElementById('btnPlay').addEventListener('click', () => setPlaying(!playing));

    // In-place UI chrome language switcher (when no paired alt-lang HTML link is configured)
    const btnLang = document.getElementById('btnLang');
    function applyUiLang(nextLang) {{
      curLang = nextLang === 'en' ? 'en' : 'zh';
      document.documentElement.setAttribute('lang', T('html_lang'));
      document.documentElement.setAttribute('data-lang', curLang);
      PHASES = (DATA.phases_i18n && DATA.phases_i18n[curLang]) || DATA.phases;
      document.querySelectorAll('[data-i18n]').forEach(el => {{
        const key = el.getAttribute('data-i18n');
        if (key && DATA.i18n[curLang][key]) el.textContent = T(key);
      }});
      document.querySelectorAll('.phase-btn').forEach((btn, i) => {{
        if (PHASES[i]) btn.textContent = PHASES[i].label;
      }});
      document.getElementById('btnPlay').textContent = playing ? T('btn_pause') : T('btn_play');
      if (btnLang) btnLang.textContent = T('btn_lang_switch');
      if (svg.classList.contains('fit-mode')) {{
        document.getElementById('btnZoomReset').textContent = T('zoom_fit');
      }}
      const btnCovEl = document.getElementById('btnCoverage');
      if (btnCovEl && DATA.coverage && DATA.coverage.has_diff_summary) {{
        const cov = DATA.coverage;
        btnCovEl.textContent = cov.ok
          ? T('cov_ok_fmt').replace('{{covered}}', cov.covered).replace('{{total}}', cov.total)
          : T('cov_err_fmt').replace('{{uncovered}}', cov.uncovered.length).replace('{{total}}', cov.total);
      }}
      applyPhase(phaseIdx);
    }}
    if (btnLang) {{
      btnLang.addEventListener('click', () => applyUiLang(curLang === 'zh' ? 'en' : 'zh'));
    }}

    // Hold-to-Compare Before button
    const holdBtn = document.getElementById('btnHoldBefore');
    function startHold() {{
      if (savedBeforeHold !== null) return;
      savedBeforeHold = {{ idx: phaseIdx, playing }};
      setPlaying(false);
      holdBtn.classList.add('holding');
      applyPhase(0);
    }}
    function endHold() {{
      if (savedBeforeHold === null) return;
      holdBtn.classList.remove('holding');
      const prev = savedBeforeHold;
      savedBeforeHold = null;
      applyPhase(prev.idx);
      if (prev.playing) setPlaying(true);
    }}
    holdBtn.addEventListener('mousedown', startHold);
    holdBtn.addEventListener('touchstart', (e) => {{ e.preventDefault(); startHold(); }});
    window.addEventListener('mouseup', endHold);
    window.addEventListener('touchend', endHold);

    // Spacebar to toggle playback
    document.addEventListener('keydown', (e) => {{
      if (e.code === 'Space' && (!e.target || e.target.tagName !== 'BUTTON')) {{
        e.preventDefault();
        setPlaying(!playing);
      }}
    }});

    document.getElementById('btnTheme').addEventListener('click', () => {{
      const root = document.documentElement;
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      document.getElementById('btnTheme').textContent = next === 'dark' ? '☀️' : '🌙';
    }});

    document.querySelectorAll('.phase-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        setPlaying(false);
        const idx = PHASES.findIndex(p => p.id === btn.dataset.setPhase);
        applyPhase(idx >= 0 ? idx : 0);
      }});
    }});

    // Coverage Reconciliation Drawer
    const btnCov = document.getElementById('btnCoverage');
    const covDrawer = document.getElementById('covDrawer');
    if (btnCov) {{
      btnCov.addEventListener('click', () => {{
        const open = covDrawer.classList.toggle('open');
        if (!open) return;
        const cov = DATA.coverage;
        const blocks = [];
        if (cov.uncovered && cov.uncovered.length > 0) {{
          blocks.push(
            '<div style="color:var(--red);font-weight:600">' + escHtml(T('cov_drawer_uncovered')) + '</div>' +
            '<div class="cov-list">' + cov.uncovered.map(f =>
              escHtml((f.repo ? f.repo + ':' : '') + f.path + ' (+' + f.added + '/-' + f.deleted + ')')
            ).join('<br>') + '</div>'
          );
        }} else {{
          blocks.push('<div style="color:var(--green);font-weight:600">' + escHtml(T('cov_drawer_ok_prefix')) + cov.total + escHtml(T('cov_drawer_ok_suffix')) + '</div>');
        }}
        if (cov.muted_groups && cov.muted_groups.length > 0) {{
          cov.muted_groups.forEach(g => {{
            blocks.push(
              '<div><strong>' + escHtml(T('cov_drawer_muted')) + escHtml(g.group) + '</strong></div>' +
              '<div class="cov-list">' + g.files.map(f => escHtml(f.path)).join(' · ') + '</div>'
            );
          }});
        }}
        covDrawer.innerHTML = blocks.join('');
      }});
    }}

    // Layer Visibility Toggles (L0..L5) & Focus Layering
    const btnClearFocus = document.getElementById('btnClearFocus');
    let activeFocusKey = '';

    function clearFocusLayer() {{
      activeFocusKey = '';
      svg.setAttribute('data-focus-active', 'false');
      svg.querySelectorAll('.focus-hit').forEach(el => el.classList.remove('focus-hit'));
      svg.querySelectorAll('.band-focused').forEach(el => el.classList.remove('band-focused'));
      svg.querySelectorAll('.selected-node').forEach(n => n.classList.remove('selected-node'));
      if (btnClearFocus) btnClearFocus.classList.remove('show');
    }}

    function focusNodeNeighborhood(nid) {{
      if (activeFocusKey === 'node:' + nid) {{
        clearFocusLayer();
        return;
      }}
      clearFocusLayer();
      svg.setAttribute('data-prd-active', 'false');
      svg.querySelectorAll('.prd-match').forEach(el => el.classList.remove('prd-match'));
      activeFocusKey = 'node:' + nid;
      const connectedNodes = new Set([nid]);
      svg.querySelectorAll('.arch-edge').forEach(edge => {{
        const f = edge.dataset.from || '';
        const t = edge.dataset.to || '';
        if (f === nid || t === nid) {{
          edge.classList.add('focus-hit');
          if (f) connectedNodes.add(f);
          if (t) connectedNodes.add(t);
        }}
      }});
      svg.querySelectorAll('.edge-label').forEach(lbl => {{
        const f = lbl.dataset.from || '';
        const t = lbl.dataset.to || '';
        if (f === nid || t === nid) lbl.classList.add('focus-hit');
      }});
      svg.querySelectorAll('.arch-node').forEach(node => {{
        if (connectedNodes.has(node.dataset.node)) node.classList.add('focus-hit');
      }});
      svg.setAttribute('data-focus-active', 'true');
      if (btnClearFocus) btnClearFocus.classList.add('show');
    }}

    function focusSwimlaneLayer(layerVal, labelText) {{
      if (activeFocusKey === 'band:' + layerVal) {{
        clearFocusLayer();
        return;
      }}
      clearFocusLayer();
      svg.setAttribute('data-prd-active', 'false');
      svg.querySelectorAll('.prd-match').forEach(el => el.classList.remove('prd-match'));
      setPlaying(false);
      applyPhase(PHASES.length - 1);
      activeFocusKey = 'band:' + layerVal;
      const layerNodes = new Set();
      svg.querySelectorAll('.arch-node').forEach(node => {{
        if (String(node.dataset.layer) === String(layerVal)) {{
          layerNodes.add(node.dataset.node);
          node.classList.add('focus-hit');
        }}
      }});
      const relatedNodes = new Set(layerNodes);
      svg.querySelectorAll('.arch-edge').forEach(edge => {{
        const f = edge.dataset.from || '';
        const t = edge.dataset.to || '';
        if (layerNodes.has(f) || layerNodes.has(t)) {{
          edge.classList.add('focus-hit');
          if (f) relatedNodes.add(f);
          if (t) relatedNodes.add(t);
        }}
      }});
      svg.querySelectorAll('.edge-label').forEach(lbl => {{
        const f = lbl.dataset.from || '';
        const t = lbl.dataset.to || '';
        if (layerNodes.has(f) || layerNodes.has(t)) lbl.classList.add('focus-hit');
      }});
      svg.querySelectorAll('.arch-node').forEach(node => {{
        if (relatedNodes.has(node.dataset.node)) node.classList.add('focus-hit');
      }});
      svg.querySelectorAll('.lane-group').forEach(g => {{
        if (String(g.dataset.bandLayer) === String(layerVal)) g.classList.add('band-focused');
      }});
      svg.setAttribute('data-focus-active', 'true');
      if (btnClearFocus) btnClearFocus.classList.add('show');
      document.getElementById('inspTitle').textContent = T('focus_lane_title') + labelText;
      document.getElementById('inspTag').textContent = T('focus_lane_tag_a') + layerNodes.size + T('focus_lane_tag_b') + relatedNodes.size + T('focus_lane_tag_c');
      document.getElementById('inspRight').textContent = '';
      document.getElementById('inspDesc').textContent = T('focus_lane_desc');
      document.getElementById('inspContract').classList.remove('show');
      document.getElementById('inspSchema').innerHTML = '';
      document.getElementById('inspFiles').innerHTML = '';
    }}

    document.querySelectorAll('[data-layer-toggle]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        const layerKey = btn.dataset.layerToggle;
        const nowActive = btn.classList.toggle('active');
        svg.setAttribute('data-hide-' + layerKey, nowActive ? 'false' : 'true');
      }});
    }});
    if (btnClearFocus) {{
      btnClearFocus.addEventListener('click', clearFocusLayer);
    }}
    svg.querySelectorAll('[data-band-trigger]').forEach(hdr => {{
      hdr.addEventListener('click', (e) => {{
        e.stopPropagation();
        const lv = hdr.dataset.bandTrigger;
        const txt = (hdr.querySelector('text') && hdr.querySelector('text').textContent) || ('L' + lv);
        focusSwimlaneLayer(lv, txt);
      }});
    }});
    svg.addEventListener('click', (e) => {{
      if (!e.target.closest('.arch-node') && !e.target.closest('[data-band-trigger]')) {{
        if (activeFocusKey) clearFocusLayer();
      }}
    }});

    // Repository Spotlight Filter (multi-repo)
    document.querySelectorAll('.repo-pill[data-repo]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        clearFocusLayer();
        const targetRepo = btn.dataset.repo;
        document.querySelectorAll('.repo-pill[data-repo]').forEach(b => b.classList.toggle('active', b === btn));
        document.querySelectorAll('.pill').forEach(b => b.classList.toggle('active', b.dataset.prd === 'all'));
        document.querySelectorAll('.rw-pill').forEach(b => b.classList.toggle('active', b.dataset.rw === 'all'));
        if (targetRepo === 'all') {{
          svg.setAttribute('data-prd-active', 'false');
          svg.querySelectorAll('.prd-match').forEach(el => el.classList.remove('prd-match'));
          return;
        }}
        setPlaying(false);
        applyPhase(PHASES.length - 1);
        svg.setAttribute('data-prd-active', 'true');
        let matchedCount = 0;
        svg.querySelectorAll('.arch-node').forEach(el => {{
          const rs = (el.dataset.repos || '').split(',').filter(Boolean);
          const hit = rs.includes(targetRepo);
          if (hit) matchedCount += 1;
          el.classList.toggle('prd-match', hit);
        }});
        svg.querySelectorAll('.arch-edge, .edge-label').forEach(el => {{
          el.classList.remove('prd-match');
        }});
        document.getElementById('inspTitle').textContent = T('repo_filter_title') + targetRepo;
        document.getElementById('inspTag').textContent = T('repo_filter_tag_a') + matchedCount + T('repo_filter_tag_b');
        document.getElementById('inspRight').textContent = '';
        document.getElementById('inspDesc').textContent = T('repo_filter_desc_a') + targetRepo + T('repo_filter_desc_b');
        document.getElementById('inspContract').classList.remove('show');
        document.getElementById('inspSchema').innerHTML = '';
        document.getElementById('inspFiles').innerHTML = '';
      }});
    }});

    // Rework Version History Spotlight
    document.querySelectorAll('.rw-pill').forEach(btn => {{
      btn.addEventListener('click', () => {{
        clearFocusLayer();
        const rw = btn.dataset.rw;
        document.querySelectorAll('.rw-pill').forEach(b => b.classList.toggle('active', b === btn));
        document.querySelectorAll('.pill').forEach(b => b.classList.toggle('active', b.dataset.prd === 'all'));
        document.querySelectorAll('.repo-pill[data-repo]').forEach(b => b.classList.toggle('active', b.dataset.repo === 'all'));
        if (rw === 'all') {{
          svg.setAttribute('data-prd-active', 'false');
          svg.querySelectorAll('.prd-match').forEach(el => el.classList.remove('prd-match'));
          return;
        }}
        const h = (DATA.revision && DATA.revision.history) ? DATA.revision.history[Number(rw)] : null;
        if (!h) return;
        setPlaying(false);
        applyPhase(PHASES.length - 1);
        svg.setAttribute('data-prd-active', 'true');
        const targetNodes = new Set(h.nodes || []);
        svg.querySelectorAll('.arch-node').forEach(el => {{
          el.classList.toggle('prd-match', targetNodes.has(el.dataset.node));
        }});
        svg.querySelectorAll('.arch-edge, .edge-label').forEach(el => {{
          el.classList.remove('prd-match');
        }});
        document.getElementById('inspTitle').textContent =
          T('rw_title') + h.version + (h.rework_id ? ' (' + h.rework_id + ')' : '');
        document.getElementById('inspTag').textContent = h.sha ? 'commit ' + h.sha : T('rw_tag_fallback');
        document.getElementById('inspRight').textContent = T('repo_filter_tag_a') + targetNodes.size + T('repo_filter_tag_b');
        document.getElementById('inspDesc').textContent = h.summary || '';
        document.getElementById('inspContract').classList.remove('show');
        document.getElementById('inspSchema').innerHTML = '';
        document.getElementById('inspFiles').innerHTML = '';
      }});
    }});

    // PRD Spotlight + Inspector Sync
    document.querySelectorAll('.pill').forEach(btn => {{
      btn.addEventListener('click', () => {{
        clearFocusLayer();
        const prd = btn.dataset.prd;
        document.querySelectorAll('.pill').forEach(b => b.classList.toggle('active', b === btn));
        document.querySelectorAll('.rw-pill').forEach(b => b.classList.toggle('active', b.dataset.rw === 'all'));
        document.querySelectorAll('.repo-pill[data-repo]').forEach(b => b.classList.toggle('active', b.dataset.repo === 'all'));
        if (prd === 'all') {{
          svg.setAttribute('data-prd-active', 'false');
          svg.querySelectorAll('.prd-match').forEach(el => el.classList.remove('prd-match'));
          return;
        }}
        setPlaying(false);
        applyPhase(PHASES.length - 1);
        let matchedNodes = 0;
        svg.querySelectorAll('[data-prds]').forEach(el => {{
          const tags = (el.getAttribute('data-prds') || '').split(',').filter(Boolean);
          const hit = tags.includes(prd);
          if (hit && el.classList.contains('arch-node')) matchedNodes += 1;
          el.classList.toggle('prd-match', hit);
        }});
        svg.setAttribute('data-prd-active', matchedNodes > 0 ? 'true' : 'false');
        const info = DATA.prds[prd];
        if (info) {{
          const stLabel = info.status === 'pass' ? T('prd_pass') : info.status === 'warn' ? T('prd_warn') : T('prd_gap');
          document.getElementById('inspTitle').textContent = T('prd_item_title') + info.label;
          document.getElementById('inspTag').textContent = stLabel;
          document.getElementById('inspRight').textContent = info.verify || '';
          document.getElementById('inspDesc').textContent =
            T('prd_req_prefix') + info.requirement + T('prd_actual_sep') + info.actual;
          document.getElementById('inspContract').classList.remove('show');
          document.getElementById('inspSchema').innerHTML = '';
          document.getElementById('inspFiles').innerHTML = '';
        }}
      }});
    }});

    // Node Click Inspector + Neighborhood Focus Layering + Direct GitLab/GitHub Links
    svg.querySelectorAll('.arch-node').forEach(node => {{
      node.addEventListener('click', (e) => {{
        e.stopPropagation();
        const nid = node.dataset.node;
        focusNodeNeighborhood(nid);
        if (activeFocusKey === 'node:' + nid) {{
          node.classList.add('selected-node');
        }}
        const info = DATA.nodes[nid];
        if (!info) return;
        document.getElementById('inspTitle').textContent = info.name;
        const repoPrefix = (info.repos && info.repos.length > 0) ? '[' + info.repos.join(' + ') + '] · ' : '';
        document.getElementById('inspTag').textContent = repoPrefix + info.role + (info.delta ? ' · ' + info.delta : '');
        document.getElementById('inspRight').textContent = info.line_hint || '';
        document.getElementById('inspDesc').textContent = info.summary || '';
        const contractEl = document.getElementById('inspContract');
        if (info.contract) {{
          contractEl.textContent = T('contract_prefix') + info.contract;
          contractEl.classList.add('show');
        }} else {{
          contractEl.classList.remove('show');
        }}
        const schemaHost = document.getElementById('inspSchema');
        if (info.schema_delta && info.schema_delta.length > 0) {{
          schemaHost.innerHTML = info.schema_delta.map(s => {{
            const op = s.op === '+' ? 'op-add' : (s.op === '-' ? 'op-del' : 'op-mod');
            const note = s.note ? '<span class="snote">· ' + escHtml(s.note) + '</span>' : '';
            return '<span class="schema-chip ' + op + '"><strong>' + escHtml(s.op) + ' ' + escHtml(s.col) + '</strong>' + note + '</span>';
          }}).join('');
        }} else {{
          schemaHost.innerHTML = '';
        }}
        const filesHost = document.getElementById('inspFiles');
        if (info.files && info.files.length > 0) {{
          filesHost.innerHTML = info.files.map(f => {{
            const shortName = f.path.split('/').slice(-2).join('/');
            const rIdx = (DATA.repos && f.repo && DATA.repos[f.repo] !== undefined) ? DATA.repos[f.repo] : 0;
            const repoTag = f.repo ? '<span class="frepo" style="color:var(--repo-' + rIdx + ')">' + escHtml(f.repo) + '</span>' : '';
            const stat = f.added !== null ? '<span class="fstat">+' + f.added + '/-' + f.deleted + '</span>' : '';
            const rwDot = f.in_latest_rework ? '<span style="color:var(--amber)">' + escHtml(T('latest_rework_dot')) + '</span>' : '';
            if (f.gitlab_url) {{
              return '<a class="file-chip" href="' + escHtml(f.gitlab_url) + '" target="_blank" rel="noopener">' +
                     repoTag + rwDot + escHtml(shortName) + stat + ' ↗</a>';
            }}
            return '<span class="file-chip" title="' + escHtml(f.path) + '">' + repoTag + rwDot + escHtml(shortName) + stat + '</span>';
          }}).join('');
        }} else {{
          filesHost.innerHTML = '';
        }}
      }});
    }});

    initViewport();
    applyPhase(0);
    scheduleNext();
  </script>
</body>
</html>
"""


def render_mr_handoff_markdown(
    spec: dict[str, Any],
    coverage: dict[str, Any],
    revision: dict[str, Any] | None = None,
    lang: str = "auto",
) -> str:
    """Generate a concise GitLab MR / GitHub PR handoff summary (bilingual ZH / EN)."""
    eff_lang = detect_lang(spec, lang)
    is_en = eff_lang == "en"
    rev = revision or resolve_revision(spec, coverage)
    rev_tag = f"[{rev['label']}]" + (f" (`{rev['head_ref']}`)" if rev["head_ref"] else "")
    if is_en:
        lines = [
            f"## Architecture Review Handoff {rev_tag}: {spec.get('prd_id', '')} ({spec.get('title', '')})",
            "",
        ]
    else:
        lines = [
            f"## 架构级审阅交接 {rev_tag}：{spec.get('prd_id', '')}（{spec.get('title', '')}）",
            "",
        ]
    if rev["summary"]:
        if is_en:
            prev_hint = f" (vs `{rev['prev_ref']}`)" if rev["prev_ref"] else ""
            lines.append(f"- **Revision Notes{prev_hint}**: {rev['summary']}")
        else:
            prev_hint = f"（相对 `{rev['prev_ref']}`）" if rev["prev_ref"] else ""
            lines.append(f"- **本版返修说明{prev_hint}**：{rev['summary']}")
    if coverage["has_diff_summary"]:
        cov_icon = "✅" if coverage["ok"] else "⚠️"
        if is_en:
            lines.append(
                f"- **File Coverage**: {cov_icon} `{coverage['covered_files']}/{coverage['total_files']}` files mapped"
                f" (`+{coverage['insertions']} / -{coverage['deletions']}` lines)"
            )
        else:
            lines.append(
                f"- **变更覆盖**：{cov_icon} `{coverage['covered_files']}/{coverage['total_files']}` 文件已映射"
                f"（`+{coverage['insertions']} / -{coverage['deletions']}` 行）"
            )
    if spec.get("pre_deploy_alerts"):
        lines.append("- **Pre-Deploy Alerts**:" if is_en else "- **上线前置红灯**：")
        for a in spec["pre_deploy_alerts"]:
            lines.append(f"  - `[{a.get('level', 'ALERT').upper()}]` {a.get('text', '')}")

    focus_nodes = [n for n in spec.get("nodes", []) if n.get("state") in ("ddl", "modified", "removed")]
    risk_edges = [e for e in spec.get("edges", []) if e.get("risk")]
    hosts = coverage.get("hosts") or []
    platform_label = "GitHub" if hosts == ["github"] else ("GitHub / GitLab" if len(hosts) > 1 else "GitLab")
    if focus_nodes or risk_edges:
        lines.append("")
        lines.append(
            f"### Focus Review Points on {platform_label}" if is_en else f"### 需在 {platform_label} 专注核对"
        )
        for n in focus_nodes[:5]:
            efiles = coverage["enriched_node_files"].get(n["id"], [])
            links = []
            for f in efiles[:2]:
                if f.get("gitlab_url"):
                    links.append(f"[`{f['path'].split('/')[-1]}`]({f['gitlab_url']})")
                else:
                    links.append(f"`{f['path']}`")
            link_str = " / ".join(links) if links else f"`{n.get('line_hint', '')}`"
            if is_en:
                lines.append(f"- **{n.get('name')}** (`{n.get('state')}`): {n.get('summary', '')} → {link_str}")
            else:
                lines.append(f"- **{n.get('name')}**（`{n.get('state')}`）：{n.get('summary', '')} → {link_str}")
        for e in risk_edges:
            if e.get("label"):
                if is_en:
                    lines.append(f"- **Risk Edge**: `{e['from']} → {e['to']}` ({e['label']})")
                else:
                    lines.append(f"- **风险连线**：`{e['from']} → {e['to']}`（{e['label']}）")

    prd_items = spec.get("prd_items", [])
    if prd_items:
        lines.append("")
        lines.append("### PRD Verification Status" if is_en else "### PRD 条目状态")
        for p in prd_items:
            icon = "🟢" if p.get("status") == "pass" else ("🟡" if p.get("status") == "warn" else "🔴")
            if is_en:
                lines.append(f"- {icon} **{p.get('label')}**: {p.get('actual', '')} ({p.get('verify', '')})")
            else:
                lines.append(f"- {icon} **{p.get('label')}**：{p.get('actual', '')}（{p.get('verify', '')}）")

    unmapped_hints = coverage.get("unmapped_edge_hints") or []
    if unmapped_hints:
        lines.append("")
        lines.append(
            "### Static Dependency Hints (Unmapped Cross-Node Refs)"
            if is_en
            else "### 静态依赖线索提示（未画连线的跨节点引用）"
        )
        for uh in unmapped_hints[:8]:
            ev = (f" (`{uh['evidence']}`)" if is_en else f"（`{uh['evidence']}`）") if uh.get("evidence") else ""
            lines.append(f"- `{uh['from_node']}` → `{uh['to_node']}` [{uh.get('kind', 'import')}]{ev}")

    if rev["history"]:
        lines.append("")
        lines.append("### Revision History" if is_en else "### 返修版本历史")
        for h in rev["history"]:
            rid = f" ({h['rework_id']})" if h.get("rework_id") else ""
            sha = f" `{h['sha']}`" if h.get("sha") else ""
            sep = ": " if is_en else "："
            lines.append(f"- **{h.get('version', '')}{rid}**{sha}{sep}{h.get('summary', '')}")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render arch-diff.json into a self-contained offline animated HTML architecture diff."
    )
    parser.add_argument("--spec", required=True, help="Path to arch-diff.json")
    parser.add_argument("--diff-summary", default="", help="Optional diff-summary.json from extract_diff_summary.py")
    parser.add_argument(
        "--mr-url",
        "--pr-url",
        dest="mr_url",
        action="append",
        default=[],
        help="Optional GitLab MR or GitHub PR URL override: NAME=https://.../merge_requests/123 or .../pull/123",
    )
    parser.add_argument("--output", "-o", required=True, help="Output standalone HTML path")
    parser.add_argument(
        "--mr-summary",
        "--pr-summary",
        dest="mr_summary",
        default="",
        help="Optional output path for concise GitLab MR / GitHub PR Markdown summary",
    )
    parser.add_argument("--version", default="", help="Revision version label, e.g. v1, v2, v4 (overrides spec.revision.version)")
    parser.add_argument("--rework-id", default="", help="Optional rework round ID, e.g. RW-001 (overrides spec.revision.rework_id)")
    parser.add_argument(
        "--lang",
        default="auto",
        choices=["auto", "zh", "en"],
        help="UI language for HTML chrome and PR/MR handoff summary (default: auto-detected from spec)",
    )
    parser.add_argument(
        "--alt-lang-href",
        default="",
        help="Optional URL/path to paired translated HTML diagram (turns top-bar language toggle into a direct link)",
    )
    parser.add_argument(
        "--gallery-href",
        default="",
        help="Optional URL/path back to a demo gallery index page",
    )
    parser.add_argument(
        "--strict-coverage",
        action="store_true",
        help="Exit non-zero if any file in diff-summary.json is not covered by nodes or muted_files",
    )
    args = parser.parse_args(argv)

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    diff_summary = (
        json.loads(Path(args.diff_summary).read_text(encoding="utf-8"))
        if args.diff_summary
        else None
    )

    cli_mr_urls: dict[str, str] = {}
    for item in args.mr_url:
        if "=" not in item:
            parser.error(f"Invalid --mr-url format (expected NAME=URL): {item}")
        k, v = item.split("=", 1)
        cli_mr_urls[k.strip()] = v.strip()

    eff_lang = detect_lang(spec, args.lang)
    coverage = reconcile_coverage(spec, diff_summary, cli_mr_urls)
    revision = resolve_revision(spec, coverage, cli_version=args.version, cli_rework_id=args.rework_id)
    html_out = render_html(
        spec,
        coverage,
        revision=revision,
        lang=eff_lang,
        alt_lang_href=args.alt_lang_href,
        gallery_href=args.gallery_href,
    )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")

    if args.mr_summary:
        mr_path = Path(args.mr_summary)
        mr_path.parent.mkdir(parents=True, exist_ok=True)
        mr_path.write_text(
            render_mr_handoff_markdown(spec, coverage, revision=revision, lang=eff_lang),
            encoding="utf-8",
        )

    status_msg = {
        "output": str(out_path),
        "lang": eff_lang,
        "version": revision["version"],
        "rework_id": revision["rework_id"],
        "head_ref": revision["head_ref"],
        "layout": spec.get("layout", "layered"),
        "coverage_ok": coverage["ok"],
        "covered_files": coverage["covered_files"],
        "total_files": coverage["total_files"],
        "uncovered_count": len(coverage["uncovered"]),
        "edge_hints_total": coverage.get("edge_hints_total", 0),
        "unmapped_edge_hints": len(coverage.get("unmapped_edge_hints") or []),
    }
    try:
        sys.stdout.write(json.dumps(status_msg, ensure_ascii=False) + "\n")
    except UnicodeEncodeError:
        sys.stdout.write(json.dumps(status_msg, ensure_ascii=True) + "\n")

    if args.strict_coverage and coverage["has_diff_summary"] and not coverage["ok"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
