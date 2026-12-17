# PRD Arch Diff (v2.2)

[**English**](./README.md) | **简体中文**

[![CI](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml/badge.svg)](https://github.com/HardToFd/prd-arch-diff/actions/workflows/ci.yml)
[![在线示例 中文](https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E7%A4%BA%E4%BE%8B-18%20%E8%AF%AD%E8%A8%80%20(%E4%B8%AD%E6%96%87)-38bdf8.svg)](https://hardtofd.github.io/prd-arch-diff/index.zh.html)
[![Live Demos EN](https://img.shields.io/badge/Live%20Demos-18%20Languages%20(EN)-0ea5e9.svg)](https://hardtofd.github.io/prd-arch-diff/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B%20stdlib%20only-3776AB.svg)](./scripts/extract_diff_summary.py)

**面向 AI 辅助代码审阅的确定性、100% 离线动态架构 Diff 演变图与 PR/MR 审阅交接生成器 —— 覆盖全部主流编程语言，原生支持中英双语。**

纯 Python 3 标准库实现 · 零第三方依赖 · 零外部 CDN · 内置中英双语界面与交接文档 · 原生支持 GitHub（`#diff-<sha256>`）与 GitLab（`#<sha1>`）文件 Diff 精准锚点直跳。

---

## 为什么需要 `prd-arch-diff`？

当 AI 一次性产出跨多文件甚至跨多仓库的改动时，人类审阅者真正的痛点往往不是单行语法，而是**系统级核验**：
- *架构图有没有漏画某个被改到的文件？* → **`--strict-coverage`** 与真实 `git diff` 做 100% 确定性对账，只要有任意文件未被节点或静音样板桶覆盖，直接以退出码 `2` 阻断。
- *架构到底怎么演变的？* → **多阶段动效演变**（`改前 → 移除 → 改既有/DDL → 新增 → 改后`，以及双写迁移 `migration`、数仓血缘 `lineage`）+ **按住看改前**，彻底告别静态 Mermaid 图。
- *PRD 验收条款是否全部落地？* → **PRD 映射胶囊**高亮关联模块与连线，并展示每条需求的核验状态（`pass` / `warn` / `gap`）。
- *跨模块依赖有没有遗漏？* → **多语言路径级静态依赖线索（`edge_hints`）**自动扫描 import、包目录、`#include`、同包 JVM/C#/PHP/Swift 引用及 SQL 表血缘，提示未连线的跨节点引用。
- *内网/断网环境能不能用？* → 单文件 100% 离线 HTML，内联 SVG/CSS/JS，内置 `🌐 EN / 中文` 切换，零外部网络请求。

## 核心能力

- **零穿越正交布线引擎**：自动完成 `layered`（自上而下分层架构，含独立左侧层级标尺槽、同行标签自适应间距、跨层外侧高速走廊）与 `pipeline`（自左向右数据流水线）布局、四向端口分配、二维标签防碰撞与像素级文字适配。
- **6 层语义化 SVG 图层体系与交互控制**：严格 z-order 分层（`L0` 架构泳道底带 → `L1` 普通依赖边 → `L2` 琥珀风险边 → `L3` 未动/护栏锚定节点 → `L4` 抬升阴影变更节点 → `L5` 连线标签），支持逐层显隐开关、泳道标头聚焦、点击节点邻域聚焦高亮。
- **原生中英双语 HTML 与审阅交接（`--lang zh|en|auto`）**：自动识别 spec 语言或显式指定中/英文；顶部自带 `🌐 中文 / EN` 切换按钮（单文件支持界面文案即时原地切换，配对双语图可通过 `--alt-lang-href` 一键互跳）；PR/MR Markdown 交接摘要同步输出对应语言。
- **GitHub & GitLab 双平台锚点**：根据 `git remote get-url origin` 或 `--pr-url` / `--mr-url` 自动识别 GitHub（`#diff-<sha256>`）与 GitLab（`#<sha1>`）。
- **全编程语言生态支持（18 大语言）**：覆盖 **Rust、Go、TypeScript/JavaScript、Python、Java、Kotlin、Scala、C++、C、C#/.NET、PHP、Ruby、Swift、Dart/Flutter、Elixir、SQL、Protobuf、Lua、Shell** 的符号提取、语言占比统计（`languages`）、路径级 `edge_hints` 与锁文件/样板自动折叠。
- **外置 `.archdiff.json` 仓库配置**：按仓库自定义 `boilerplate_patterns`、`ddl_patterns` 与 `host`。
- **数仓建模一等公民支持**：`lineage` 血缘动效模式、表契约横幅（`contract`）、字段 Delta 胶囊（`schema_delta`）与新建 DDL 表 `only-after` 阶段隔离。
- **多轮返修历史追踪**：记录 `v1 → v2 → v3` 审阅版本，并在图上标记最新一轮返修改动的文件与模块。

---

## 全编程语言在线交互式 HTML 示例画廊（18 生态 · 中文 & English）

直接浏览完整在线画廊：**[简体中文画廊 ↗](https://hardtofd.github.io/prd-arch-diff/index.zh.html)** | **[English Gallery ↗](https://hardtofd.github.io/prd-arch-diff/)**，或点击下方任意语言的 **中文 / EN** 链接，直接在浏览器打开由真实公开提交生成、100% 通过 `--strict-coverage` 与零视觉碰撞审计的动态架构图（每张图顶部均可一键切换 `🌐 中文 / EN`、`L0–L5` 图层开关、按住看改前，并可点击文件胶囊直跳 GitHub `#diff-<sha256>`）：

| 编程语言生态 | 真实开源仓库 | 真实提交 / PR | 已做好交互式 HTML 图（中文 / EN） | 布局 / 覆盖率 |
| :--- | :--- | :--- | :--- | :--- |
| **Rust + TS + Python** | [`openai/codex`](https://github.com/openai/codex) | [`58c431d`](https://github.com/openai/codex/commit/58c431d48970ad6c3cbfba8098be01933634bbf7) ([PR #68467](https://github.com/openai/codex/pull/68467)) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/rust-codex.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/rust-codex.html) | `layered` · `20/20` ✓ |
| **Go + TSX + CUE** | [`grafana/grafana`](https://github.com/grafana/grafana) | [`7d3e4e7`](https://github.com/grafana/grafana/commit/7d3e4e7de3f0782eafb2be82f3abea6e52509684) ([PR #138956](https://github.com/grafana/grafana/pull/138956)) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/go-grafana.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/go-grafana.html) | `layered` · `30/30` ✓ |
| **Java + Scala + JSON** | [`apache/kafka`](https://github.com/apache/kafka) | [`bcf27bd`](https://github.com/apache/kafka/commit/bcf27bde7e98d9d79a7dcf0439ce6b31ce89481a) ([PR #24531](https://github.com/apache/kafka/pull/24531)) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/java-kafka.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/java-kafka.html) | `layered` · `27/27` ✓ |
| **Python** | [`apache/airflow`](https://github.com/apache/airflow) | [`76594a1`](https://github.com/apache/airflow/commit/76594a13f27bca10b1a74dc08b829419f7563847) (#78210) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/python-airflow.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/python-airflow.html) | `layered` · `4/4` ✓ |
| **TypeScript / JS** | [`microsoft/TypeScript`](https://github.com/microsoft/TypeScript) | [`f191c11`](https://github.com/microsoft/TypeScript/commit/f191c11d34751f5e5a78d11a2e4a7fbc76265e51) (#65977) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/typescript-ts.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/typescript-ts.html) | `pipeline` · `7/7` ✓ |
| **C++** | [`duckdb/duckdb`](https://github.com/duckdb/duckdb) | [`91843ab`](https://github.com/duckdb/duckdb/commit/91843abe6b86244aefe63c4820602215a456c309) (#30462) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/cpp-duckdb.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/cpp-duckdb.html) | `layered` · `4/4` ✓ |
| **C** | [`redis/redis`](https://github.com/redis/redis) | [`6231fc2`](https://github.com/redis/redis/commit/6231fc2f6665a2218cda3b8d42ec0c80f4236343) (#16399) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/c-redis.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/c-redis.html) | `layered` · `7/7` ✓ |
| **C# / .NET** | [`dotnet/aspnetcore`](https://github.com/dotnet/aspnetcore) | [`1244a9f`](https://github.com/dotnet/aspnetcore/commit/1244a9feb3d2ca23f37646e9a7c019c14a8893ac) (#70081) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/csharp-aspnetcore.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/csharp-aspnetcore.html) | `layered` · `5/5` ✓ |
| **PHP** | [`laravel/framework`](https://github.com/laravel/framework) | [`14ff938`](https://github.com/laravel/framework/commit/14ff93840fd4352f90bcab2a5601c797b82de233) (#62954) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/php-laravel.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/php-laravel.html) | `layered` · `3/3` ✓ |
| **Kotlin** | [`ktorio/ktor`](https://github.com/ktorio/ktor) | [`e1b99b9`](https://github.com/ktorio/ktor/commit/e1b99b97f972d7fb087852cf41917ccd34bd40fe) (#6045) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/kotlin-ktor.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/kotlin-ktor.html) | `layered` · `20/20` ✓ |
| **Ruby** | [`rails/rails`](https://github.com/rails/rails) | [`95057c8`](https://github.com/rails/rails/commit/95057c8d82c23e6bd0b7afc82227531d5f9e7f91) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/ruby-rails.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/ruby-rails.html) | `layered` · `5/5` ✓ |
| **Swift** | [`vapor/vapor`](https://github.com/vapor/vapor) | [`0740c65`](https://github.com/vapor/vapor/commit/0740c65b45c0dd9db20286e252d59359e4d20059) (#3590) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/swift-vapor.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/swift-vapor.html) | `layered`（增删改齐全）· `24/24` ✓ |
| **Dart / Flutter** | [`flutter/flutter`](https://github.com/flutter/flutter) | [`654165b`](https://github.com/flutter/flutter/commit/654165be994f484c58e07bf3636763ec0b4bbb57) (#194173) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/dart-flutter.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/dart-flutter.html) | `layered` · `4/4` ✓ |
| **Elixir** | [`phoenixframework/phoenix`](https://github.com/phoenixframework/phoenix) | [`296abf4`](https://github.com/phoenixframework/phoenix/commit/296abf422aa71ac9c36605e5af8fa747b421ffc1) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/elixir-phoenix.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/elixir-phoenix.html) | `layered` · `7/7` ✓ |
| **SQL / 数仓建模** | [`dbt-labs/jaffle-shop`](https://github.com/dbt-labs/jaffle-shop) | [`8285cfc`](https://github.com/dbt-labs/jaffle-shop/commit/8285cfc0972acb823495a61552a8ae356ac9bbe7) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/sql-dbt-lineage.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/sql-dbt-lineage.html) | `pipeline / lineage` · `4/4` ✓ |
| **Protobuf** | [`envoyproxy/data-plane-api`](https://github.com/envoyproxy/data-plane-api) | [`9750c5b`](https://github.com/envoyproxy/data-plane-api/commit/9750c5b1627a763523a14ba953f02936c51fe22c) (#49757) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/protobuf-envoy.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/protobuf-envoy.html) | `pipeline` · `3/3` ✓ |
| **Lua** | [`Kong/kong`](https://github.com/Kong/kong) | [`6605dd8`](https://github.com/Kong/kong/commit/6605dd81630d5f239514cf0dcdf77b51b878bd24) (#15046) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/lua-kong.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/lua-kong.html) | `layered` · `11/11` ✓ |
| **Shell** | [`nvm-sh/nvm`](https://github.com/nvm-sh/nvm) | [`2c3c814`](https://github.com/nvm-sh/nvm/commit/2c3c81460220c3164d991cfcd68f130dc85e25e2) (v0.42.0) | [**中文图 ↗**](https://hardtofd.github.io/prd-arch-diff/demos/shell-nvm.zh.html) · [**EN ↗**](https://hardtofd.github.io/prd-arch-diff/demos/shell-nvm.html) | `pipeline` · `4/4` ✓ |

> **10 秒本地复现任意示例**（无 blob 浅克隆，无需下载完整仓库历史）：
> ```bash
> git clone --depth 15 --filter=blob:none --no-checkout https://github.com/apache/kafka.git /tmp/kafka
> python3 scripts/extract_diff_summary.py --repo kafka=/tmp/kafka::bcf27bd~1..bcf27bd -o arch-diff-out/diff-summary.json
> ```

---

## Token 开销与多模型实测基准

得益于 **`extract_diff_summary.py` 确定性压缩（`0` token）→ AI 仅编写紧凑 `arch-diff.json` → `render_arch_diff.py` 确定性渲染 HTML（`0` token）** 的三段式架构，即使面对 30 文件、7 层深目录的大型 PR，实际 LLM token 消耗依然极低。

![PRD Arch Diff 11 模型 Token 开销与耗时实测基准](./docs/assets/token-benchmark-zh.svg)

### 统一基准样本与单位说明
- **真实提交**：[`grafana/grafana` PR #138956（`7d3e4e7`）](https://github.com/grafana/grafana/commit/7d3e4e7de3f0782eafb2be82f3abea6e52509684) — **Go + TSX + CUE**，横跨 7 层目录共 **30 个改动文件**（`+2,380 / -281` 行、`31` 条静态依赖线索 `edge_hints`、含 `3` 个自动生成的 `toggles_gen.*` 样板文件）。
- **坐标单位**：Token 轴统一采用 **`k tokens`（千 token，`1k = 1,000`）** 并按新增输入 / 缓存命中 / 输出（含思考）分色堆叠；耗时轴采用 **`s`（秒）**；文件与产物大小采用 **`KB`**。
- **Stage 1 确定性压缩（`0` LLM token）**：原始 `git diff` **`150.9 KB`（`3,546` 行）** → 结构化 `diff-summary.json` **`39.3 KB`**（**输入体积直降 `74.0%`**）。
- **Stage 3 确定性渲染（`0` LLM token）**：模型仅输出 `~5.7–18.8 KB` JSON → 自动生成 **`~88.7–112.3 KB`** 完整离线交互式动画 HTML（**零输出 token 完成 `6–15×` 产物展开**）。

### 1. 单轮纯 Spec 生成对比（`--no-tools`、`--thinking low`、单轮直出 — 8 模型）

8 个模型在干净空工作目录接收完全一致的输入（`spec-schema.md` `4.9 KB` + `diff-summary.json` `39.3 KB`），产出统一由 `render_arch_diff.py --strict-coverage` 与 5 项视觉碰撞脚本自动验收：

| 模型 | 新增输入 (Uncached) | 缓存命中 (Cache Read) | 输出 (含思考) | 总 Token | API 耗时 | `--strict-coverage`（首轮） | 图结构（节点 / 边 / 未连线线索） | 视觉重叠 | 渲染 HTML |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | ---: |
| **GPT-6-Luna** | 19.3k | 0 | **1.6k** | **20.9k** | 31.3s | **30/30 ✓** | `7 / 11 / 2` | **0 ✓** | 98.4 KB |
| **GPT-6.2-Astra** | 19.4k | 0 | 2.3k | 21.8k | 54.2s | **30/30 ✓** | `9 / 17 / 0` | 2 处标签 | 104.3 KB |
| **GPT-5.6-Luna** | 19.3k | 0 | 3.4k | 22.7k | 63.3s | 29/30 ✗（漏 1 文件）\* | `9 / 14 / 6` | **0 ✓** | 104.4 KB |
| **MiniMax-M4** | 21.6k | 0.2k | 5.3k | 27.2k | 44.5s | **30/30 ✓** | `8 / 12 / 0` | 1 处标签 | 102.1 KB |
| **GPT-6.3-Astra** | 22.8k | 0 | 4.4k | 27.2k | 90.7s | **30/30 ✓** | `10 / 18 / 0` | 2 处标签 | 112.3 KB |
| **GPT-6.2-Sol** | 24.8k | 0 | 2.8k | 27.6k | 58.7s | **30/30 ✓** | `9 / 13 / 4` | 3 处标签 | 103.6 KB |
| **DeepSeek-V4-Flash** | 17.9k | 5.6k | 4.9k | 28.4k | **15.0s** | **30/30 ✓** | `9 / 14 / 6` | **0 ✓** | 104.4 KB |
| **DeepSeek-Chat** | 23.5k | 0 | 7.6k | 31.2k | 24.0s | **30/30 ✓** | `9 / 16 / 1` | **0 ✓** | 105.4 KB |

*\*`GPT-5.6-Luna` 单轮生成时遗漏了 30 个文件中的 1 个（`pkg/services/ngalert/prom/groupwriter/sequences.go`），在渲染前即被 `--strict-coverage` 以退出码 `2` 精准拦截，直观验证了确定性覆盖率校验的必要性。*

### 2. 完整 Agent Skill 闭环对比（多轮工具调用：读 Schema + 读 Diff + 写 Spec + 跑 `--strict-coverage` — 3 档位）

端到端自主代理执行（包含工具读文件、写 `arch-diff.json` 并调用 `render_arch_diff.py --strict-coverage` 校验闭环）：

| 模型档位 | 工具轮次 | 新增输入 (Uncached) | 缓存命中 (Cache Read) | 输出 (含思考) | 总 Token | 端到端耗时 | `--strict-coverage` | 图结构（节点 / 边 / 未连线线索） | 视觉重叠 |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
| **Gemini（`Flash-Lite` 档）** | 7 | **28.9k** | 75.5k | **3.0k** | **107.4k** | **12.0s** | **30/30 ✓** | `5 / 4 / 3` | **0 ✓** |
| **Gemini（`Flash` 档）** | 6 | 45.7k | 140.6k | 8.8k | 195.1k | 44.0s | **30/30 ✓** | `8 / 16 / 0` | 1 处标签 |
| **Gemini（`Pro` 档）** | 6 | 57.6k | 164.5k | 20.7k | 242.9k | 86.0s | **30/30 ✓** | `9 / 16 / 0` | 1 处标签 |

> **基于 11 组实测数据的选型建议**：
> - **日常 PR 高性价比甜点区（`< 35s` 且 `< 6k` 输出）**：**`GPT-6-Luna`**（总耗仅 `20.9k`、输出仅 `1.6k`）、**`DeepSeek-V4-Flash`**（`15.0s`）与 **`Gemini Flash-Lite`**（`12.0s`、输出 `3.0k`）全部实现 `30/30` 严格覆盖与 `0` 视觉重叠。
> - **架构完整度 × 低 Token 最佳平衡**：**`GPT-6.2-Astra`** 仅消耗 **`21.8k`**（输出 `2.3k`）即把全部 31 条静态 `edge_hints` 连线清零（`9 节点 / 17 边 / 0 遗漏`）；**`GPT-6.3-Astra`** 产出最细粒度的架构拓扑（`10 节点 / 18 边 / 0 遗漏`），但耗时偏长（`90.7s`）。
> - **多轮 Skill 闭环中 Prompt Cache 命中率达 72%–75%**：6–7 轮工具交互中，累计缓存命中 `75.5k–164.5k` token，实际新增非缓存输入控制在 `28.9k–57.6k` token。

---

## 目录结构

```text
prd-arch-diff/
├── LICENSE                          # MIT 开源协议
├── README.md                        # 英文主文档、18 语言示例与 CI 指南
├── README.zh-CN.md                  # 简体中文文档、18 语言示例与 CI 指南
├── SKILL.md                         # Agent Skill 入口（支持 Codex / Antigravity / Claude Code）
├── agents/openai.yaml               # Codex 技能元数据
├── scripts/
│   ├── extract_diff_summary.py      # 多仓全语言 Diff 与路径级静态依赖线索提取器
│   ├── render_arch_diff.py          # 零 CDN 双语（中/英）动态 HTML 与 PR/MR 交接渲染器
│   └── test_prd_arch_diff.py        # 独立单元测试套件（18 项测试）
├── references/
│   └── spec-schema.md               # arch-diff.json 与 .archdiff.json 完整字段规范
├── examples/
│   ├── layered-service.json         # 分层业务服务示例
│   ├── pipeline-lineage.json        # 数仓血缘与 DDL 示例
│   └── archdiff.config.example.json # 仓库级 .archdiff.json 配置示例
└── ci/
    ├── github-actions-arch-diff.yml # GitHub Actions PR 评论与产物归档流水线
    └── gitlab-ci-arch-diff.yml      # GitLab CI 产物归档与交接流水线
```

## 30 秒快速上手

运行单元测试并渲染两个内置示例（支持 `--lang zh`、`--lang en` 或默认 `--lang auto` 自动识别）：

```bash
python3 scripts/test_prd_arch_diff.py -v
python3 scripts/render_arch_diff.py --spec examples/layered-service.json --lang zh -o preview-layered.zh.html --pr-summary preview-layered.zh.md
python3 scripts/render_arch_diff.py --spec examples/pipeline-lineage.json --lang en -o preview-lineage.html --pr-summary preview-lineage.md
```

在你自己的代码仓库中运行：

```bash
python3 scripts/extract_diff_summary.py \
  --repo my-app=/path/to/repo::main..HEAD \
  -o ./arch-diff-out/diff-summary.json

# 编写 ./arch-diff-out/arch-diff.json（或通过 SKILL.md 让 AI 代理自动生成）

python3 scripts/render_arch_diff.py \
  --spec ./arch-diff-out/arch-diff.json \
  --diff-summary ./arch-diff-out/diff-summary.json \
  --lang zh \
  --strict-coverage \
  -o ./arch-diff-out/arch-diff-v1.html \
  --pr-summary ./arch-diff-out/pr-handoff-v1.md
```

通过 `--alt-lang-href` 为中英两版架构图加上顶栏一键互跳按钮：

```bash
python3 scripts/render_arch_diff.py --spec arch-diff.zh.json --lang zh --alt-lang-href arch-diff.html -o arch-diff.zh.html
python3 scripts/render_arch_diff.py --spec arch-diff.en.json --lang en --alt-lang-href arch-diff.zh.html -o arch-diff.html
```

## 安装为 Agent Skill

将 `prd-arch-diff/` 克隆或复制到对应编码代理的技能目录即可生效：

- **Codex**：`git clone https://github.com/HardToFd/prd-arch-diff.git ~/.codex/skills/prd-arch-diff`
- **Antigravity（工作区级）**：`git clone https://github.com/HardToFd/prd-arch-diff.git <REPO>/.agents/skills/prd-arch-diff`
- **Antigravity（全局级）**：`git clone https://github.com/HardToFd/prd-arch-diff.git ~/.gemini/config/skills/prd-arch-diff`
- **Claude Code**：`git clone https://github.com/HardToFd/prd-arch-diff.git ~/.claude/skills/prd-arch-diff`

## 仓库级配置（`.archdiff.json`）

可在任意仓库根目录放置可选的 `.archdiff.json`（参见 `examples/archdiff.config.example.json`）：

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

## CI / PR 自动化集成

- **GitHub Actions**：将 `ci/github-actions-arch-diff.yml` 复制到 `.github/workflows/arch-diff.yml`。
- **GitLab CI**：在 `.gitlab-ci.yml` 中引入或按需调整 `ci/gitlab-ci-arch-diff.yml`。
