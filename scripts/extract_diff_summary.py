#!/usr/bin/env python3
"""Deterministic multi-repo git diff extractor for PRD architecture diff visualization.

Extracts compact file/symbol summaries, classifies boilerplate/DDL/modified/added/deleted
files, detects lightweight cross-file dependency hints, and computes GitLab (SHA1) or
GitHub (SHA256) diff anchor URLs without feeding raw diffs to an LLM.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Sequence


COMMON_BOILERPLATE_PATTERNS = (
    re.compile(r"(^|/)go\.sum$"),
    re.compile(r"(^|/)package-lock\.json$"),
    re.compile(r"(^|/)yarn\.lock$"),
    re.compile(r"(^|/)pnpm-lock\.yaml$"),
    re.compile(r"(^|/)composer\.lock$"),
    re.compile(r"(^|/)Cargo\.lock$"),
    re.compile(r"(^|/)MODULE\.bazel\.lock$"),
    re.compile(r"(^|/)gradle\.lockfile$"),
    re.compile(r"(^|/)Gemfile\.lock$"),
    re.compile(r"(^|/)Package\.resolved$"),
    re.compile(r"(^|/)Podfile\.lock$"),
    re.compile(r"(^|/)pubspec\.lock$"),
    re.compile(r"(^|/)mix\.lock$"),
    re.compile(r"(^|/)packages\.lock\.json$"),
    re.compile(r"(^|/)flake\.lock$"),
    re.compile(r"(^|/)bun\.lockb?$"),
    re.compile(r"(^|/)poetry\.lock$"),
    re.compile(r"(^|/)uv\.lock$"),
    re.compile(r"\.pb\.(?:go|cc|h)$"),
    re.compile(r"_pb2(?:_grpc)?\.py$"),
    re.compile(r"\.gen\.(?:d\.ts|ts|tsx|js|go)$"),
    re.compile(r"_gen\.(?:go|json|csv|ts)$"),
    re.compile(r"\.(?:g|freezed)\.dart$"),
    re.compile(r"\.(?:Designer|g)\.cs$"),
    re.compile(r"\.snap$"),
    re.compile(r"\.zst$"),
    re.compile(r"(^|/)mock_[^/]+\.go$"),
    re.compile(r"(^|/)vendor/"),
    re.compile(r"(^|/)node_modules/"),
    re.compile(r"(^|/)dist/"),
)

INTERNAL_BOILERPLATE_PATTERNS: tuple[re.Pattern[str], ...] = ()
DEFAULT_PROFILE = "oss"

BOILERPLATE_PATTERNS = INTERNAL_BOILERPLATE_PATTERNS + COMMON_BOILERPLATE_PATTERNS

DDL_PATTERNS = (
    re.compile(r"\.sql$", re.IGNORECASE),
    re.compile(r"(^|/)migrations?/", re.IGNORECASE),
)

SYMBOL_PATTERNS = (
    # PHP / JS / TS / Lua / Shell functions
    re.compile(r"^\+\s*(?:public|protected|private)?\s*(?:static\s+)?function\s+([A-Za-z_]\w*)\s*\("),
    # Go / Swift func
    re.compile(r"^\+\s*(?:(?:public|internal|private|fileprivate|open|static|override|final|mutating)\s+)*func\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w*)\s*[(<]"),
    # Python / Ruby / Scala / Elixir def
    re.compile(r"^\+\s*(?:async\s+)?(?:defp?|defmodule)\s+(?:self\.)?([A-Za-z_][\w\.]*)"),
    # Kotlin fun
    re.compile(r"^\+\s*(?:(?:public|internal|private|protected|override|suspend|inline|operator)\s+)*fun\s+(?:<[^>]+>\s*)?(?:[A-Za-z_]\w*\.)?([A-Za-z_]\w*)\s*\("),
    # JS / TS export function
    re.compile(r"^\+\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)\s*[(<]"),
    # Multi-language type declarations (TS/JS/Java/C#/Kotlin/Scala/PHP/Ruby/Swift/Dart/C++)
    re.compile(
        r"^\+\s*(?:(?:export|default|public|protected|private|internal|fileprivate|open|static|final|abstract|sealed|partial|data|value|case)\s+)*"
        r"(?:class|interface|trait|type|enum(?:\s+class)?|record|struct|protocol|actor|mixin|extension|module|namespace|object|typedef)\s+([A-Za-z_][\w\.:]*)"
    ),
    # Rust pub fn / struct / enum / trait
    re.compile(r"^\+\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:fn|struct|enum|trait)\s+([A-Za-z_]\w*)"),
    # Protobuf message / service / rpc
    re.compile(r"^\+\s*(?:message|service|rpc)\s+([A-Za-z_]\w*)"),
    # SQL DDL
    re.compile(r"^\+\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\"'\w\.]+)", re.IGNORECASE),
    re.compile(r"^\+\s*CREATE\s+(?:OR\s+REPLACE\s+)?VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\"'\w\.]+)", re.IGNORECASE),
    re.compile(r"^\+\s*ALTER\s+TABLE\s+([`\"'\w\.]+)", re.IGNORECASE),
)

SQL_COL_LINE_RE = re.compile(
    r"^([+-])\s*`?([A-Za-z_][A-Za-z0-9_]*)`?\s+"
    r"(?:BIGINT|INT|TINYINT|SMALLINT|VARCHAR|CHAR|STRING|TEXT|DECIMAL|DOUBLE|FLOAT|BOOLEAN|BOOL|"
    r"DATETIME|DATE|TIMESTAMP|BITMAP|HLL|JSON|JSONB|ARRAY|MAP|STRUCT|COMMENT\b)",
    re.IGNORECASE,
)
SQL_KEYWORDS = {
    "select", "from", "where", "and", "or", "as", "on", "union", "create", "replace",
    "view", "table", "alter", "primary", "unique", "duplicate", "aggregate", "key",
    "partition", "distributed", "properties", "index", "comment", "cast", "sum",
    "coalesce", "case", "when", "then", "else", "end", "null", "not", "default",
    "engine", "values", "group", "order", "by", "having", "left", "right", "inner",
    "join", "with", "into", "insert", "update", "delete", "set", "drop", "add",
}

HUNK_HEADER_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,\d+)?\s+@@(.*)$")

CODE_IMPORT_PATTERNS = (
    # JS / TS: import ... from './foo', export ... from './foo', or require('./foo')
    re.compile(r"""(?:(?:import|export)\s+[^;\n]*?\s+from\s+|require\s*\(\s*)['"]([^'"]+)['"]"""),
    # Python: from pkg.mod import ... / import pkg.mod
    re.compile(r"""^\s*from\s+([A-Za-z0-9_\.]+)\s+import\b""", re.MULTILINE),
    re.compile(r"""^\s*import\s+([A-Za-z0-9_\.]+)\b""", re.MULTILINE),
    # Go: "path/to/pkg"
    re.compile(r"""^\s*(?:import\s+)?(?:[A-Za-z_]\w*\s+)?"([A-Za-z0-9_\-./]+)"\s*$""", re.MULTILINE),
    # PHP: use Foo\Bar\Baz;
    re.compile(r"""^\s*use\s+([A-Za-z0-9_\\]+)\s*(?:as\s+\w+)?\s*;""", re.MULTILINE),
    # Rust: use crate::foo::bar; or workspace crate use foo_crate::{A, B};
    re.compile(r"""^\s*(?:pub(?:\([^)]*\))?\s+)?use\s+([A-Za-z_][A-Za-z0-9_:{} ,\n\t*]+?)\s*;""", re.MULTILINE),
)

SQL_TABLE_REF_RE = re.compile(
    r"""\b(?:FROM|JOIN|INTO|UPDATE)\s+`?([A-Za-z_][A-Za-z0-9_\.]*)`?""",
    re.IGNORECASE,
)

JVM_EXTS = {".java", ".kt", ".kts", ".scala"}
JVM_PACKAGE_RE = re.compile(r"^\s*package\s+([A-Za-z_][A-Za-z0-9_.]*)\s*;?", re.MULTILINE)
JVM_IMPORT_RE = re.compile(
    r"^\s*import\s+(static\s+)?([A-Za-z_][A-Za-z0-9_.{}\s,*=>]+?)\s*(?:;|$)",
    re.MULTILINE,
)
JVM_SRC_ROOT_RE = re.compile(r"(?:^|/)src/(?:main|test|testFixtures)/(?:java|kotlin|scala)/(.+)$")

CPP_EXTS = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx", ".mm", ".m"}
CPP_INCLUDE_RE = re.compile(r'^\s*#\s*include\s*([<"])([^>"]+)[>"]', re.MULTILINE)
CS_NAMESPACE_RE = re.compile(r"^\s*namespace\s+([A-Za-z_][A-Za-z0-9_.]*)\s*[;{]", re.MULTILINE)
CS_USING_RE = re.compile(r"^\s*(?:global\s+)?using\s+(?:static\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s*;", re.MULTILINE)
PHP_NAMESPACE_RE = re.compile(r"^\s*namespace\s+([A-Za-z_][A-Za-z0-9_\\]*)\s*[;{]", re.MULTILINE)
PHP_USE_RE = re.compile(r"^\s*use\s+([A-Za-z_][A-Za-z0-9_\\{}\s,]+?)\s*;", re.MULTILINE)
RUBY_REQ_REL_RE = re.compile(r"""^\s*require_relative\s*\(?\s*['"]([^'"]+)['"]""", re.MULTILINE)
RUBY_REQ_RE = re.compile(r"""^\s*require\s*\(?\s*['"]([^'"]+)['"]""", re.MULTILINE)
DART_IMPORT_RE = re.compile(r"""^\s*(?:import|export|part)\s+['"]([^'"]+)['"]""", re.MULTILINE)
SWIFT_IMPORT_RE = re.compile(r"^\s*(?:@testable\s+)?import\s+(?:(?:class|struct|enum|protocol|func|typealias)\s+)?([A-Za-z_]\w*)", re.MULTILINE)
ELIXIR_USE_RE = re.compile(r"^\s*(?:alias|import|use|require)\s+([A-Za-z_][A-Za-z0-9_.{} \t,]+)", re.MULTILINE)
PROTO_IMPORT_RE = re.compile(r'^\s*import\s+(?:public\s+|weak\s+)?"([^"]+)"\s*;', re.MULTILINE)
LUA_REQ_RE = re.compile(r"""require\s*\(?\s*['"]([^'"]+)['"]""")
SHELL_SOURCE_RE = re.compile(r"""^\s*(?:source|\.)\s+['"]?([^\s'"]+)['"]?""", re.MULTILINE)

EXT_TO_LANGUAGE = {
    ".go": "go", ".rs": "rust", ".ts": "typescript", ".tsx": "typescript",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".py": "python", ".java": "java", ".kt": "kotlin", ".kts": "kotlin", ".scala": "scala",
    ".c": "c", ".h": "c/c++", ".cc": "cpp", ".cpp": "cpp", ".cxx": "cpp",
    ".hpp": "cpp", ".hh": "cpp", ".hxx": "cpp", ".m": "objc", ".mm": "objcpp",
    ".cs": "csharp", ".php": "php", ".rb": "ruby", ".swift": "swift", ".dart": "dart",
    ".ex": "elixir", ".exs": "elixir", ".lua": "lua", ".sh": "shell", ".bash": "shell",
    ".zsh": "shell", ".sql": "sql", ".proto": "protobuf", ".cue": "cue",
}


def resolve_boilerplate_patterns(
    profile: str = "",
    extra_patterns: Sequence[str] = (),
) -> tuple[re.Pattern[str], ...]:
    active_profile = (profile or DEFAULT_PROFILE).strip().lower()
    base: list[re.Pattern[str]] = list(COMMON_BOILERPLATE_PATTERNS)
    if active_profile == "internal":
        base = list(INTERNAL_BOILERPLATE_PATTERNS) + base
    for raw in extra_patterns:
        if raw:
            base.append(re.compile(str(raw)))
    return tuple(base)


def resolve_ddl_patterns(extra_patterns: Sequence[str] = ()) -> tuple[re.Pattern[str], ...]:
    base = list(DDL_PATTERNS)
    for raw in extra_patterns:
        if raw:
            base.append(re.compile(str(raw), re.IGNORECASE))
    return tuple(base)


def load_archdiff_config(repo_path: str, config_path: str = "") -> dict[str, Any]:
    """Load optional .archdiff.json from explicit path or repository root."""
    candidates: list[Path] = []
    if config_path:
        candidates.append(Path(config_path))
    if repo_path:
        candidates.append(Path(repo_path) / ".archdiff.json")
    for p in candidates:
        if p.exists() and p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except (OSError, json.JSONDecodeError):
                return {}
    return {}


def detect_git_host(url: str, explicit_host: str = "") -> str:
    """Detect whether a repo or review URL targets GitHub or GitLab."""
    if explicit_host:
        h = explicit_host.strip().lower()
        if h in ("github", "gitlab"):
            return h
    low = (url or "").strip().lower()
    if "github.com" in low or "/pull/" in low:
        return "github"
    return "gitlab"


def remote_to_web_url(remote_url: str) -> str:
    """Convert git SSH/HTTPS remote URL to clean HTTPS web repo URL (strips credentials & .git)."""
    raw = (remote_url or "").strip()
    if not raw:
        return ""
    if raw.endswith(".git"):
        raw = raw[:-4]
    # ssh://git@host:port/group/repo
    m_ssh_scheme = re.match(r"^ssh://(?:[^@]+@)?([^/:]+)(?::\d+)?/(.+)$", raw)
    if m_ssh_scheme:
        return f"https://{m_ssh_scheme.group(1)}/{m_ssh_scheme.group(2).lstrip('/')}"
    # git@host:group/repo
    m_scp = re.match(r"^(?:[^@]+@)?([A-Za-z0-9._-]+):(.+)$", raw)
    if m_scp and "://" not in raw:
        return f"https://{m_scp.group(1)}/{m_scp.group(2).lstrip('/')}"
    # http(s)://[user:pass@]host[:port]/group/repo
    m_http = re.match(r"^(https?://)(?:[^@/]+@)?(.+)$", raw)
    if m_http:
        return f"{m_http.group(1)}{m_http.group(2).rstrip('/')}"
    return ""


def gitlab_diff_anchor(filepath: str) -> str:
    return hashlib.sha1(filepath.encode("utf-8")).hexdigest()


def github_diff_anchor(filepath: str) -> str:
    return "diff-" + hashlib.sha256(filepath.encode("utf-8")).hexdigest()


def diff_anchor(filepath: str, host: str = "gitlab") -> str:
    if host == "github":
        return github_diff_anchor(filepath)
    return gitlab_diff_anchor(filepath)


def build_compare_file_url(
    web_url: str,
    base_sha: str,
    head_sha: str,
    filepath: str,
    host: str = "",
) -> str:
    if not web_url or not base_sha or not head_sha:
        return ""
    resolved_host = detect_git_host(web_url, host)
    anchor = diff_anchor(filepath, resolved_host)
    # Use /compare/ (without /-/) for compatibility with GitHub, legacy GitLab (<13), and modern GitLab
    return f"{web_url.rstrip('/')}/compare/{base_sha}...{head_sha}#{anchor}"


def build_gitlab_compare_file_url(web_url: str, base_sha: str, head_sha: str, filepath: str) -> str:
    return build_compare_file_url(web_url, base_sha, head_sha, filepath, host="gitlab")


def build_review_file_url(review_url: str, filepath: str, host: str = "") -> str:
    if not review_url:
        return ""
    resolved_host = detect_git_host(review_url, host)
    base = review_url.rstrip("/")
    if resolved_host == "github":
        if not base.endswith("/files"):
            base = f"{base}/files"
        return f"{base}#{github_diff_anchor(filepath)}"
    if not base.endswith("/diffs"):
        base = f"{base}/diffs"
    return f"{base}#{gitlab_diff_anchor(filepath)}"


def build_gitlab_file_url(mr_url: str, filepath: str) -> str:
    return build_review_file_url(mr_url, filepath, host="gitlab")


def run_git(repo_path: str, args: list[str]) -> str:
    proc = subprocess.run(
        ["git", "-C", repo_path, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed in {repo_path}: {proc.stderr.strip()}")
    return proc.stdout


def classify_file(
    path: str,
    git_status: str,
    boilerplate_patterns: Sequence[re.Pattern[str]] | None = None,
    ddl_patterns: Sequence[re.Pattern[str]] | None = None,
) -> str:
    norm = path.replace("\\", "/")
    active_ddl = ddl_patterns if ddl_patterns is not None else DDL_PATTERNS
    active_bp = boilerplate_patterns if boilerplate_patterns is not None else BOILERPLATE_PATTERNS
    if any(p.search(norm) for p in active_ddl):
        return "ddl"
    if any(p.search(norm) for p in active_bp):
        return "boilerplate"
    if git_status.startswith("D"):
        return "deleted"
    if git_status.startswith("A"):
        return "added"
    if git_status.startswith("R"):
        return "renamed"
    return "modified"


def extract_symbols_and_hunks(
    repo_path: str,
    diff_range: str,
    filepath: str,
    is_sql: bool = False,
) -> tuple[list[str], list[int], list[dict[str, str]]]:
    try:
        patch = run_git(repo_path, ["diff", "--no-renames", "-U0", diff_range, "--", filepath])
    except RuntimeError:
        return [], [], []
    symbols: list[str] = []
    seen: set[str] = set()
    first_lines: list[int] = []
    sql_cols: list[dict[str, str]] = []
    seen_cols: set[tuple[str, str]] = set()
    for line in patch.splitlines():
        hm = HUNK_HEADER_RE.match(line)
        if hm:
            ln = int(hm.group(1))
            if ln > 0 and len(first_lines) < 6:
                first_lines.append(ln)
            ctx = hm.group(2).strip()
            if ctx and len(symbols) < 8:
                fn_m = re.search(
                    r"(?:function|func|fun|defp?|defmodule|fn|class|interface|struct|enum|trait|protocol|actor|mixin|extension|module|namespace|object|message|service|rpc|impl(?:\s*<[^>]+>)?|type|CREATE\s+(?:OR\s+REPLACE\s+)?(?:TABLE|VIEW))\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\"'A-Za-z_][\w\.`\"']*)",
                    ctx,
                    re.IGNORECASE,
                )
                if fn_m:
                    sym = fn_m.group(1).strip("`\"'")
                    if sym and sym not in seen:
                        seen.add(sym)
                        symbols.append(sym)
            continue
        if is_sql and (line.startswith("+") or line.startswith("-")) and not line.startswith(("+++", "---")):
            cm = SQL_COL_LINE_RE.match(line)
            if cm and len(sql_cols) < 16:
                op, col = cm.group(1), cm.group(2)
                if col.lower() not in SQL_KEYWORDS and (op, col) not in seen_cols:
                    seen_cols.add((op, col))
                    sql_cols.append({"op": op, "col": col})
        if line.startswith("+") and not line.startswith("+++"):
            for pat in SYMBOL_PATTERNS:
                sm = pat.match(line)
                if sm:
                    sym = sm.group(1).strip("`\"'")
                    if sym and sym not in seen and len(symbols) < 8:
                        seen.add(sym)
                        symbols.append(sym)
                    break
    return symbols, first_lines, sql_cols


def _read_changed_file_text(repo_path: str, head_sha: str, rel_path: str) -> str:
    """Read file content at head_sha via git show, falling back to working tree file."""
    if repo_path and head_sha:
        try:
            proc = subprocess.run(
                ["git", "-C", repo_path, "show", f"{head_sha}:{rel_path}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            if proc.returncode == 0 and len(proc.stdout) <= 262144 and b"\x00" not in proc.stdout[:4096]:
                return proc.stdout.decode("utf-8", errors="ignore")
        except OSError:
            pass
    if repo_path:
        full_p = Path(repo_path) / rel_path
        if full_p.exists() and full_p.is_file():
            try:
                if full_p.stat().st_size <= 262144:
                    return full_p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                return ""
    return ""


def _extract_import_leaves(raw_imp: str) -> list[str]:
    """Expand single or brace-grouped imports (e.g. Rust `use pkg::{A, B}`) into leaf tokens."""
    cleaned = re.sub(r"\s+", " ", raw_imp).strip()
    if "{" in cleaned and "}" in cleaned:
        inner = cleaned[cleaned.find("{") + 1 : cleaned.rfind("}")]
        tokens: list[str] = []
        for part in inner.split(","):
            seg = part.strip().split(" as ")[0].strip()
            if not seg or seg in ("*", "self"):
                continue
            leaf = seg.replace("\\", "/").replace("::", "/").rsplit("/", 1)[-1].lower()
            if leaf:
                tokens.append(leaf)
        return tokens
    norm = cleaned.split(" as ")[0].strip().replace("\\", "/").replace("::", "/").replace(".", "/")
    leaf = norm.rsplit("/", 1)[-1].lower()
    return [leaf] if leaf else []


GENERIC_SYMBOLS = {
    "config", "error", "errors", "result", "client", "server", "state", "params",
    "response", "options", "context", "builder", "handler", "service", "manager",
    "request", "default", "module", "helper", "common", "utils", "types",
}


def _posix_normpath(path_str: str) -> str:
    parts: list[str] = []
    for seg in path_str.replace("\\", "/").split("/"):
        if not seg or seg == ".":
            continue
        if seg == "..":
            if parts:
                parts.pop()
        else:
            parts.append(seg)
    return "/".join(parts)


def _strip_ext(path_str: str) -> str:
    low = path_str.lower()
    for ext in (
        ".d.ts", ".tsx", ".ts", ".jsx", ".mjs", ".cjs", ".js", ".py", ".go", ".rs", ".php",
        ".java", ".kts", ".kt", ".scala", ".cpp", ".cxx", ".hpp", ".hxx", ".cc", ".hh", ".c", ".h",
        ".mm", ".m", ".cs", ".rb", ".swift", ".dart", ".exs", ".ex", ".proto", ".lua", ".bash", ".zsh", ".sh",
    ):
        if low.endswith(ext):
            return path_str[: -len(ext)]
    return path_str


def _jvm_package_from_path(rel_path: str) -> str:
    m = JVM_SRC_ROOT_RE.search(rel_path.replace("\\", "/"))
    if not m:
        return ""
    sub = m.group(1)
    if "/" not in sub:
        return ""
    return sub.rsplit("/", 1)[0].replace("/", ".")


def _expand_jvm_imports(raw_imp: str, is_static: bool) -> list[str]:
    cleaned = re.sub(r"\s+", " ", raw_imp).strip()
    paths: list[str] = []
    if "{" in cleaned and "}" in cleaned:
        prefix = cleaned[: cleaned.find("{")].rstrip(". ")
        inner = cleaned[cleaned.find("{") + 1 : cleaned.rfind("}")]
        for part in inner.split(","):
            seg = part.strip()
            if "=>" in seg:
                seg = seg.split("=>", 1)[0].strip()
            if not seg or seg in ("_", "*"):
                continue
            paths.append(f"{prefix}.{seg}" if prefix else seg)
    else:
        seg = cleaned.split("=>", 1)[0].strip()
        if seg and not seg.endswith(".*") and not seg.endswith("._"):
            paths.append(seg)
    if is_static:
        # `import static com.foo.Bar.BAZ` -> also consider enclosing class `com.foo.Bar`
        expanded: list[str] = []
        for p in paths:
            expanded.append(p)
            if "." in p:
                expanded.append(p.rsplit(".", 1)[0])
        return expanded
    return paths


def _is_test_path(fpath: str) -> bool:
    low = fpath.lower()
    name = Path(low).name
    return (
        "/tests/" in low
        or "/test/" in low
        or "/spec/" in low
        or "/testfixtures/" in low
        or "_tests." in low
        or "_test." in low
        or "_spec." in low
        or "_unittest." in low
        or ".test." in low
        or ".spec." in low
        or name.startswith("test_")
        or name.endswith(("test.java", "test.scala", "test.kt", "tests.cs", "test.cs", "test.php", "tests.swift", "test.swift"))
    )


def extract_dependency_hints(
    repos_out: list[dict[str, Any]],
    max_hints: int = 40,
) -> list[dict[str, str]]:
    """Scan changed files for path-accurate import/package/SQL-table references to other changed files."""
    stem_index: dict[str, list[str]] = {}
    symbol_index: dict[str, list[str]] = {}
    table_index: dict[str, list[str]] = {}
    # Exact path indexes (with & without ext), Go pkg dirs, and namespace/module class indexes
    fullpath_index: dict[str, list[str]] = {}
    noext_index: dict[str, list[str]] = {}
    go_pkg_dirs: dict[str, list[str]] = {}
    jvm_pkg_classes: dict[str, list[tuple[str, str]]] = {}
    cs_dir_classes: dict[str, list[tuple[str, str]]] = {}
    php_dir_classes: dict[str, list[tuple[str, str]]] = {}
    swift_classes: list[tuple[str, str]] = []
    file_entries: list[tuple[str, str, str, str, dict[str, Any]]] = []

    for repo in repos_out:
        rname = repo["name"]
        rpath = repo.get("repo_path", "")
        hsha = repo.get("head_sha", "")
        for f in repo.get("files", []):
            if f.get("category") == "boilerplate" or f.get("git_status", "").startswith("D"):
                continue
            fpath = f["path"].replace("\\", "/")
            fkey = f"{rname}:{fpath}"
            file_entries.append((rname, rpath, hsha, fkey, f))

            fullpath_index.setdefault(fpath.lower(), []).append(fkey)
            noext = _strip_ext(fpath).lower()
            noext_index.setdefault(noext, []).append(fkey)

            ext = Path(fpath).suffix.lower()
            pdir = fpath.rsplit("/", 1)[0].lower() if "/" in fpath else ""
            if ext == ".go" and pdir:
                go_pkg_dirs.setdefault(pdir, []).append(fkey)

            cls_name = Path(fpath).stem
            valid_cls = len(cls_name) >= 7 and cls_name[:1].isupper() and cls_name.lower() not in GENERIC_SYMBOLS
            if not _is_test_path(fpath):
                if ext in JVM_EXTS:
                    pkg_name = _jvm_package_from_path(fpath)
                    if pkg_name and len(cls_name) >= 8 and cls_name.lower() not in GENERIC_SYMBOLS:
                        jvm_pkg_classes.setdefault(pkg_name, []).append((cls_name, fkey))
                elif ext == ".cs" and valid_cls:
                    cs_dir_classes.setdefault(pdir, []).append((cls_name, fkey))
                elif ext == ".php" and valid_cls:
                    php_dir_classes.setdefault(pdir, []).append((cls_name, fkey))
                elif ext == ".swift" and valid_cls:
                    swift_classes.append((cls_name, fkey))

            stem = Path(fpath).stem.lower()
            if (
                len(stem) >= 3
                and stem not in ("index", "main", "init", "__init__", "mod", "types", "utils", "config")
                and stem not in GENERIC_SYMBOLS
            ):
                stem_index.setdefault(stem, []).append(fkey)

            low_path = fpath.lower()
            is_test_or_gen = _is_test_path(fpath) or "/generated/" in low_path
            if not is_test_or_gen:
                for sym in f.get("symbols", []):
                    s_low = sym.split(".")[-1].lower()
                    if len(s_low) >= 6 and s_low not in GENERIC_SYMBOLS:
                        symbol_index.setdefault(s_low, []).append(fkey)

            if fpath.lower().endswith(".sql"):
                table_index.setdefault(stem, []).append(fkey)
                for sym in f.get("symbols", []):
                    tname = sym.split(".")[-1].lower()
                    if len(tname) >= 3:
                        table_index.setdefault(tname, []).append(fkey)

    # Scan production source files before test files so real architecture edges are never crowded out by max_hints
    file_entries.sort(key=lambda item: (1 if _is_test_path(item[4]["path"]) else 0))

    # Pick one canonical representative file per Go package directory (prefer non-test file)
    go_pkg_rep: dict[str, str] = {}
    for pdir, fkeys in go_pkg_dirs.items():
        pkg_leaf = pdir.rsplit("/", 1)[-1]
        non_test = [k for k in fkeys if not k.lower().endswith("_test.go")]
        pool = non_test or fkeys
        best = next((k for k in pool if Path(k.split(":", 1)[-1]).stem.lower() == pkg_leaf), pool[0])
        go_pkg_rep[pdir] = best

    hints: list[dict[str, str]] = []
    seen_pairs: set[tuple[str, str, str]] = set()

    def add_hint(src: str, dst: str, kind: str, evidence: str) -> bool:
        if src == dst:
            return False
        pair = (src, dst, kind)
        if pair in seen_pairs:
            return False
        seen_pairs.add(pair)
        hints.append({"from": src, "to": dst, "kind": kind, "evidence": evidence[:80]})
        return len(hints) >= max_hints

    for _rname, rpath, hsha, src_key, fmeta in file_entries:
        content = _read_changed_file_text(rpath, hsha, fmeta["path"])
        if not content:
            continue

        rel_src = fmeta["path"].replace("\\", "/")
        src_ext = Path(rel_src).suffix.lower()
        src_dir = rel_src.rsplit("/", 1)[0] if "/" in rel_src else ""

        if src_ext == ".sql":
            for m in SQL_TABLE_REF_RE.finditer(content):
                raw_tbl = m.group(1).strip("`\"'")
                short_tbl = raw_tbl.split(".")[-1].lower()
                if short_tbl in SQL_KEYWORDS:
                    continue
                for target_key in table_index.get(short_tbl, []):
                    if add_hint(target_key, src_key, "sql_ref", raw_tbl):
                        return hints
            continue

        if src_ext == ".go":
            go_pat = CODE_IMPORT_PATTERNS[3]
            for m in go_pat.finditer(content):
                raw_imp = m.group(1).strip().lower()
                if "/" not in raw_imp:
                    continue  # skip Go stdlib single-segment packages (errors, testing, fmt, etc.)
                imp_segs = [s for s in raw_imp.split("/") if s]
                if len(imp_segs) < 2:
                    continue
                # Match Go import path against changed package directories using >=2-segment exact suffix
                for pdir, rep_key in go_pkg_rep.items():
                    if pdir == src_dir.lower():
                        continue
                    if raw_imp == pdir or raw_imp.endswith("/" + pdir):
                        if add_hint(src_key, rep_key, "import", m.group(1).strip()):
                            return hints
            continue

        if src_ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
            ts_pat = CODE_IMPORT_PATTERNS[0]
            for m in ts_pat.finditer(content):
                raw_imp = m.group(1).strip()
                norm_imp = _strip_ext(raw_imp).replace("\\", "/")
                if norm_imp.startswith("."):
                    resolved = _posix_normpath(f"{src_dir}/{norm_imp}").lower()
                    targets = list(noext_index.get(resolved, [])) + list(noext_index.get(f"{resolved}/index", []))
                    for target_key in dict.fromkeys(targets):
                        if add_hint(src_key, target_key, "import", raw_imp):
                            return hints
                elif "/" in norm_imp:
                    imp_low = norm_imp.lower().lstrip("/")
                    for noext_path, fkeys in noext_index.items():
                        if noext_path == imp_low or noext_path.endswith("/" + imp_low) or noext_path.endswith("/" + imp_low + "/index"):
                            for target_key in fkeys:
                                tgt_ext = Path(target_key.split(":", 1)[-1]).suffix.lower()
                                if tgt_ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
                                    if add_hint(src_key, target_key, "import", raw_imp):
                                        return hints
            continue

        if src_ext == ".py":
            for py_pat in (CODE_IMPORT_PATTERNS[1], CODE_IMPORT_PATTERNS[2]):
                for m in py_pat.finditer(content):
                    raw_imp = m.group(1).strip()
                    slash_imp = raw_imp.replace(".", "/").lower()
                    if "/" in slash_imp:
                        for noext_path, fkeys in noext_index.items():
                            if noext_path == slash_imp or noext_path.endswith("/" + slash_imp):
                                for target_key in fkeys:
                                    if target_key.lower().endswith(".py"):
                                        if add_hint(src_key, target_key, "import", raw_imp):
                                            return hints
                    else:
                        for target_key in stem_index.get(slash_imp, []):
                            if target_key.lower().endswith(".py"):
                                if add_hint(src_key, target_key, "import", raw_imp):
                                    return hints
            continue

        if src_ext in JVM_EXTS:
            # 1. Cross-package JVM imports (Java/Kotlin/Scala interoperable, including `import static` & `{A, B}`)
            for m in JVM_IMPORT_RE.finditer(content):
                is_static = bool(m.group(1))
                for dotted in _expand_jvm_imports(m.group(2), is_static=is_static):
                    slash_imp = dotted.replace(".", "/").lower()
                    if "/" not in slash_imp:
                        continue
                    for noext_path, fkeys in noext_index.items():
                        if noext_path == slash_imp or noext_path.endswith("/" + slash_imp):
                            for target_key in fkeys:
                                if Path(target_key.split(":", 1)[-1]).suffix.lower() in JVM_EXTS:
                                    if add_hint(src_key, target_key, "import", dotted):
                                        return hints
            # 2. Same-package Java/Kotlin/Scala class references (no `import` needed in JVM same-package calls)
            pm = JVM_PACKAGE_RE.search(content)
            src_pkg = pm.group(1) if pm else _jvm_package_from_path(rel_src)
            if src_pkg and src_pkg in jvm_pkg_classes:
                for cls_name, target_key in jvm_pkg_classes[src_pkg]:
                    if target_key == src_key:
                        continue
                    if re.search(rf"\b{re.escape(cls_name)}\b", content):
                        if add_hint(src_key, target_key, "same_pkg_ref", f"{src_pkg}.{cls_name}"):
                            return hints
            continue

        if src_ext in CPP_EXTS:
            for m in CPP_INCLUDE_RE.finditer(content):
                delim, raw_inc = m.group(1), m.group(2).strip().replace("\\", "/")
                inc_low = raw_inc.lower()
                # Relative resolution first for quoted includes
                if delim == '"':
                    resolved = _posix_normpath(f"{src_dir}/{raw_inc}").lower()
                    for target_key in fullpath_index.get(resolved, []):
                        if add_hint(src_key, target_key, "include", raw_inc):
                            return hints
                # Multi-segment suffix match for project headers (skips stdlib <vector>, <stdio.h>, etc.)
                if "/" in inc_low:
                    for fp_low, fkeys in fullpath_index.items():
                        if fp_low == inc_low or fp_low.endswith("/" + inc_low):
                            for target_key in fkeys:
                                if Path(target_key.split(":", 1)[-1]).suffix.lower() in CPP_EXTS:
                                    if add_hint(src_key, target_key, "include", raw_inc):
                                        return hints
                elif delim == '"' and len(Path(inc_low).stem) >= 4:
                    for fp_low, fkeys in fullpath_index.items():
                        if fp_low.endswith("/" + inc_low) or fp_low == inc_low:
                            for target_key in fkeys:
                                if Path(target_key.split(":", 1)[-1]).suffix.lower() in CPP_EXTS:
                                    if add_hint(src_key, target_key, "include", raw_inc):
                                        return hints
            continue

        if src_ext == ".cs":
            # 1. `using Foo.Bar;` namespace-matched class references
            usings = [m.group(1).strip() for m in CS_USING_RE.finditer(content)]
            for u_ns in usings:
                ns_slash = u_ns.replace(".", "/").lower()
                if "/" not in ns_slash:
                    continue
                tail_seg = ns_slash.rsplit("/", 1)[-1]
                for cdir, clist in cs_dir_classes.items():
                    if cdir.endswith("/" + tail_seg) or cdir == tail_seg or ns_slash in cdir:
                        for cls_name, target_key in clist:
                            if target_key != src_key and re.search(rf"\b{re.escape(cls_name)}\b", content):
                                if add_hint(src_key, target_key, "using_ref", f"{u_ns}.{cls_name}"):
                                    return hints
            # 2. Same-directory / same-namespace C# class references
            for cls_name, target_key in cs_dir_classes.get(src_dir.lower(), []):
                if target_key != src_key and re.search(rf"\b{re.escape(cls_name)}\b", content):
                    if add_hint(src_key, target_key, "same_ns_ref", cls_name):
                        return hints
            continue

        if src_ext == ".php":
            # 1. PSR-4 `use App\Services\BillingService;` or grouped `use App\Services\{A, B};`
            for m in PHP_USE_RE.finditer(content):
                raw_u = re.sub(r"\s+", " ", m.group(1)).strip()
                expanded_php: list[str] = []
                if "{" in raw_u and "}" in raw_u:
                    prefix = raw_u[: raw_u.find("{")].rstrip("\\ ")
                    for part in raw_u[raw_u.find("{") + 1 : raw_u.rfind("}")].split(","):
                        seg = part.strip().split(" as ")[0].strip()
                        if seg:
                            expanded_php.append(f"{prefix}\\{seg}" if prefix else seg)
                else:
                    expanded_php.append(raw_u.split(" as ")[0].strip())
                for fqcn in expanded_php:
                    slash_u = fqcn.replace("\\", "/").lstrip("/").lower()
                    segs = [s for s in slash_u.split("/") if s]
                    if len(segs) < 2:
                        continue
                    tail2 = "/".join(segs[-2:])
                    for noext_path, fkeys in noext_index.items():
                        if noext_path.endswith("/" + tail2) or noext_path == tail2:
                            for target_key in fkeys:
                                if target_key.lower().endswith(".php"):
                                    if add_hint(src_key, target_key, "import", fqcn):
                                        return hints
            # 2. Same-directory/namespace PHP class references
            for cls_name, target_key in php_dir_classes.get(src_dir.lower(), []):
                if target_key != src_key and re.search(rf"\b{re.escape(cls_name)}\b", content):
                    if add_hint(src_key, target_key, "same_ns_ref", cls_name):
                        return hints
            continue

        if src_ext == ".rb":
            for m in RUBY_REQ_REL_RE.finditer(content):
                raw_r = m.group(1).strip()
                resolved = _posix_normpath(f"{src_dir}/{_strip_ext(raw_r)}").lower()
                for target_key in noext_index.get(resolved, []):
                    if target_key.lower().endswith(".rb"):
                        if add_hint(src_key, target_key, "require", raw_r):
                            return hints
            for m in RUBY_REQ_RE.finditer(content):
                raw_r = _strip_ext(m.group(1).strip()).replace("\\", "/").lower()
                if "/" not in raw_r:
                    continue
                for noext_path, fkeys in noext_index.items():
                    if noext_path == raw_r or noext_path.endswith("/" + raw_r):
                        for target_key in fkeys:
                            if target_key.lower().endswith(".rb"):
                                if add_hint(src_key, target_key, "require", m.group(1).strip()):
                                    return hints
            continue

        if src_ext == ".dart":
            for m in DART_IMPORT_RE.finditer(content):
                raw_d = m.group(1).strip()
                if raw_d.startswith("dart:"):
                    continue
                if raw_d.startswith("package:"):
                    sub = raw_d.split("/", 1)[-1].lower() if "/" in raw_d else ""
                    if sub:
                        for fp_low, fkeys in fullpath_index.items():
                            if fp_low == sub or fp_low.endswith("/" + sub):
                                for target_key in fkeys:
                                    if target_key.lower().endswith(".dart"):
                                        if add_hint(src_key, target_key, "import", raw_d):
                                            return hints
                else:
                    resolved = _posix_normpath(f"{src_dir}/{raw_d}").lower()
                    for target_key in fullpath_index.get(resolved, []):
                        if target_key.lower().endswith(".dart"):
                            if add_hint(src_key, target_key, "import", raw_d):
                                return hints
            continue

        if src_ext == ".swift":
            # Same-module or imported-target Swift type references
            for cls_name, target_key in swift_classes:
                if target_key != src_key and re.search(rf"\b{re.escape(cls_name)}\b", content):
                    if add_hint(src_key, target_key, "swift_ref", cls_name):
                        return hints
            continue

        if src_ext in (".ex", ".exs"):
            for m in ELIXIR_USE_RE.finditer(content):
                raw_e = m.group(1).strip()
                for mod in _expand_jvm_imports(raw_e, is_static=False):
                    # Convert CamelCase Elixir module segments to snake_case file suffix
                    snake_segs = [re.sub(r"(?<!^)(?=[A-Z])", "_", s).lower() for s in mod.split(".") if s]
                    if len(snake_segs) < 2:
                        continue
                    tail2 = "/".join(snake_segs[-2:])
                    for noext_path, fkeys in noext_index.items():
                        if noext_path.endswith("/" + tail2) or noext_path == tail2:
                            for target_key in fkeys:
                                if target_key.lower().endswith((".ex", ".exs")):
                                    if add_hint(src_key, target_key, "alias", mod):
                                        return hints
            continue

        if src_ext == ".proto":
            for m in PROTO_IMPORT_RE.finditer(content):
                raw_p = m.group(1).strip().replace("\\", "/").lower()
                for fp_low, fkeys in fullpath_index.items():
                    if fp_low == raw_p or fp_low.endswith("/" + raw_p):
                        for target_key in fkeys:
                            if target_key.lower().endswith(".proto"):
                                if add_hint(src_key, target_key, "import", m.group(1).strip()):
                                    return hints
            continue

        if src_ext == ".lua":
            for m in LUA_REQ_RE.finditer(content):
                raw_l = m.group(1).strip()
                slash_l = raw_l.replace(".", "/").lower()
                if "/" in slash_l:
                    for noext_path, fkeys in noext_index.items():
                        if noext_path == slash_l or noext_path.endswith("/" + slash_l):
                            for target_key in fkeys:
                                if target_key.lower().endswith(".lua"):
                                    if add_hint(src_key, target_key, "require", raw_l):
                                        return hints
            continue

        if src_ext in (".sh", ".bash", ".zsh"):
            for m in SHELL_SOURCE_RE.finditer(content):
                raw_s = m.group(1).strip()
                resolved = _posix_normpath(f"{src_dir}/{raw_s}").lower()
                for target_key in fullpath_index.get(resolved, []):
                    if add_hint(src_key, target_key, "source", raw_s):
                        return hints
            continue

        # Rust / other languages: brace-expanded symbol + stem resolution
        for pat in CODE_IMPORT_PATTERNS:
            for m in pat.finditer(content):
                raw_imp = re.sub(r"\s+", " ", m.group(1)).strip()
                for leaf in _extract_import_leaves(raw_imp):
                    sym_hits = symbol_index.get(leaf, [])
                    candidates = list(stem_index.get(leaf, [])) + (list(sym_hits) if len(sym_hits) <= 2 else [])
                    for target_key in dict.fromkeys(candidates):
                        tgt_ext = Path(target_key.split(":", 1)[-1]).suffix.lower()
                        if src_ext and tgt_ext and src_ext != tgt_ext:
                            continue
                        if add_hint(src_key, target_key, "import", raw_imp):
                            return hints
    return hints


def parse_repo_arg(spec: str) -> tuple[str, str, str]:
    """Parse NAME=PATH::BASE..HEAD (or NAME=PATH:BASE..HEAD safely handling Windows drive letters)."""
    if "=" not in spec:
        raise ValueError(f"Invalid --repo format (expected NAME=PATH::BASE..HEAD): {spec}")
    name, rest = spec.split("=", 1)
    if "::" in rest:
        repo_path, diff_range = rest.rsplit("::", 1)
    else:
        # Handle Windows drive letters like D:\repo:abc..def by splitting on the last ':'
        idx = rest.rfind(":")
        if idx <= 1:
            raise ValueError(f"Missing diff range in --repo: {spec}")
        repo_path, diff_range = rest[:idx], rest[idx + 1 :]
    return name.strip(), repo_path.strip(), diff_range.strip()


def extract_repo_summary(
    name: str,
    repo_path: str,
    diff_range: str,
    mr_url: str = "",
    prev_ref: str = "",
    host: str = "",
    profile: str = "",
    config_path: str = "",
) -> dict[str, Any]:
    cfg = load_archdiff_config(repo_path, config_path=config_path)
    effective_profile = profile or str(cfg.get("profile") or DEFAULT_PROFILE)
    bp_patterns = resolve_boilerplate_patterns(
        profile=effective_profile,
        extra_patterns=cfg.get("boilerplate_patterns") or (),
    )
    ddl_patterns = resolve_ddl_patterns(extra_patterns=cfg.get("ddl_patterns") or ())

    numstat_out = run_git(repo_path, ["diff", "--no-renames", "--numstat", diff_range])
    status_out = run_git(repo_path, ["diff", "--no-renames", "--name-status", diff_range])
    commits_out = run_git(repo_path, ["log", "--oneline", diff_range])

    base_expr, head_expr = ("", "HEAD")
    if ".." in diff_range:
        sep = "..." if "..." in diff_range else ".."
        base_expr, head_expr = diff_range.split(sep, 1)
    head_sha = ""
    base_sha = ""
    head_full_sha = ""
    base_full_sha = ""
    web_url = ""
    try:
        head_full_sha = run_git(repo_path, ["rev-parse", head_expr or "HEAD"]).strip()
        head_sha = head_full_sha[:9]
    except RuntimeError:
        pass
    if base_expr:
        try:
            base_full_sha = run_git(repo_path, ["rev-parse", base_expr]).strip()
            base_sha = base_full_sha[:9]
        except RuntimeError:
            pass
    try:
        remote_raw = run_git(repo_path, ["remote", "get-url", "origin"]).strip()
        web_url = remote_to_web_url(remote_raw)
    except RuntimeError:
        pass

    effective_host = detect_git_host(mr_url or web_url, host or str(cfg.get("host") or ""))
    compare_base = base_full_sha or base_sha
    compare_head = head_full_sha or head_sha
    compare_url = (
        f"{web_url.rstrip('/')}/compare/{compare_base}...{compare_head}"
        if (web_url and compare_base and compare_head)
        else ""
    )

    latest_rework_files: set[str] = set()
    prev_sha = ""
    if prev_ref:
        try:
            prev_sha = run_git(repo_path, ["rev-parse", "--short=9", prev_ref]).strip()
            delta_out = run_git(repo_path, ["diff", "--name-only", f"{prev_ref}..{head_expr or 'HEAD'}"])
            latest_rework_files = {
                ln.strip().replace("\\", "/") for ln in delta_out.splitlines() if ln.strip()
            }
        except RuntimeError:
            pass

    status_map: dict[str, str] = {}
    for line in status_out.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        code = parts[0].strip()
        path = parts[-1].strip().replace("\\", "/")
        status_map[path] = code

    files: list[dict[str, Any]] = []
    total_add = 0
    total_del = 0
    category_counts: dict[str, int] = {}
    language_counts: dict[str, int] = {}

    for line in numstat_out.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        add_s, del_s, raw_path = parts[0], parts[1], parts[-1]
        path = raw_path.replace("\\", "/")
        added = int(add_s) if add_s.isdigit() else 0
        deleted = int(del_s) if del_s.isdigit() else 0
        total_add += added
        total_del += deleted
        git_st = status_map.get(path, "M")
        cat = classify_file(path, git_st, boilerplate_patterns=bp_patterns, ddl_patterns=ddl_patterns)
        category_counts[cat] = category_counts.get(cat, 0) + 1
        lang = EXT_TO_LANGUAGE.get(Path(path).suffix.lower(), "")
        if lang:
            language_counts[lang] = language_counts.get(lang, 0) + 1

        symbols, hunk_lines, sql_cols = ([], [], [])
        if cat != "boilerplate":
            symbols, hunk_lines, sql_cols = extract_symbols_and_hunks(
                repo_path, diff_range, path, is_sql=path.lower().endswith(".sql")
            )

        file_anchor = diff_anchor(path, effective_host)
        entry: dict[str, Any] = {
            "repo": name,
            "path": path,
            "git_status": git_st,
            "category": cat,
            "added": added,
            "deleted": deleted,
            "symbols": symbols,
            "hunk_lines": hunk_lines,
            "diff_anchor": file_anchor,
            "gitlab_anchor": gitlab_diff_anchor(path),
        }
        if sql_cols:
            entry["sql_columns"] = sql_cols
        review_link = ""
        if mr_url:
            review_link = build_review_file_url(mr_url, path, host=effective_host)
        elif compare_url:
            review_link = build_compare_file_url(web_url, compare_base, compare_head, path, host=effective_host)
        if review_link:
            entry["diff_url"] = review_link
            entry["gitlab_url"] = review_link
        if prev_ref:
            entry["in_latest_rework"] = path in latest_rework_files
        files.append(entry)

    commits = [ln.strip() for ln in commits_out.splitlines() if ln.strip()]
    return {
        "name": name,
        "repo_path": repo_path,
        "host": effective_host,
        "range": diff_range,
        "base_sha": base_sha,
        "prev_sha": prev_sha,
        "head_sha": head_sha,
        "web_url": web_url,
        "compare_url": compare_url,
        "mr_url": mr_url,
        "commit_count": len(commits),
        "commits": commits[:25],
        "file_count": len(files),
        "latest_rework_file_count": len(latest_rework_files) if prev_ref else None,
        "insertions": total_add,
        "deletions": total_del,
        "category_counts": category_counts,
        "languages": language_counts,
        "files": files,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract compact deterministic multi-repo git diff summary for PRD architecture visualization."
    )
    parser.add_argument(
        "--repo",
        action="append",
        required=True,
        help="Repository spec: NAME=PATH::BASE..HEAD (repeatable for multi-repo PRDs)",
    )
    parser.add_argument(
        "--mr-url",
        "--pr-url",
        dest="mr_url",
        action="append",
        default=[],
        help="Optional GitLab MR or GitHub PR URL mapping: NAME=https://.../merge_requests/123 or .../pull/123",
    )
    parser.add_argument(
        "--host",
        choices=("", "gitlab", "github"),
        default="",
        help="Optional Git host override for diff anchor links (auto-detected from origin/PR URL by default)",
    )
    parser.add_argument(
        "--profile",
        choices=("", "internal", "oss"),
        default="",
        help="Boilerplate classification profile (defaults to build profile; overridable via .archdiff.json)",
    )
    parser.add_argument(
        "--config",
        default="",
        help="Optional path to .archdiff.json config file (also auto-discovered at repo root)",
    )
    parser.add_argument(
        "--prev-ref",
        action="append",
        default=[],
        help="Optional previous reviewed commit/ref per repo to mark latest rework delta files: NAME=SHA",
    )
    parser.add_argument(
        "--prev-summary",
        default="",
        help="Optional previous diff-summary.json path; auto-loads each repo's head_sha as prev_ref",
    )
    parser.add_argument(
        "--no-edge-hints",
        action="store_true",
        help="Disable lightweight static import/SQL-reference edge hint extraction",
    )
    parser.add_argument(
        "--output",
        "-o",
        default="",
        help="Output JSON path (defaults to stdout)",
    )
    args = parser.parse_args(argv)

    mr_map: dict[str, str] = {}
    for item in args.mr_url:
        if "=" not in item:
            parser.error(f"Invalid --mr-url/--pr-url format (expected NAME=URL): {item}")
        k, v = item.split("=", 1)
        mr_map[k.strip()] = v.strip()

    prev_map: dict[str, str] = {}
    if args.prev_summary:
        prev_path = Path(args.prev_summary)
        if prev_path.exists():
            prev_data = json.loads(prev_path.read_text(encoding="utf-8"))
            for r in prev_data.get("repos", []):
                if r.get("name") and r.get("head_sha"):
                    prev_map[str(r["name"]).strip()] = str(r["head_sha"]).strip()
    for item in args.prev_ref:
        if "=" not in item:
            parser.error(f"Invalid --prev-ref format (expected NAME=SHA): {item}")
        k, v = item.split("=", 1)
        prev_map[k.strip()] = v.strip()

    repos_out = []
    all_file_keys: list[str] = []
    total_files = 0
    total_add = 0
    total_del = 0

    for spec in args.repo:
        name, repo_path, diff_range = parse_repo_arg(spec)
        summary = extract_repo_summary(
            name,
            repo_path,
            diff_range,
            mr_url=mr_map.get(name, ""),
            prev_ref=prev_map.get(name, ""),
            host=args.host,
            profile=args.profile,
            config_path=args.config,
        )
        repos_out.append(summary)
        total_files += summary["file_count"]
        total_add += summary["insertions"]
        total_del += summary["deletions"]
        for f in summary["files"]:
            all_file_keys.append(f"{name}:{f['path']}")

    edge_hints = [] if args.no_edge_hints else extract_dependency_hints(repos_out)

    payload = {
        "schema_version": 2,
        "totals": {
            "repos": len(repos_out),
            "files": total_files,
            "insertions": total_add,
            "deletions": total_del,
        },
        "repos": repos_out,
        "all_files": all_file_keys,
        "edge_hints": edge_hints,
    }

    if args.output:
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
    else:
        try:
            sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        except UnicodeEncodeError:
            sys.stdout.write(json.dumps(payload, ensure_ascii=True, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
