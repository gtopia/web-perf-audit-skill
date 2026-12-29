<p align="right">🌐 <b>简体中文</b> · <a href="README_EN.md"><b>English →</b></a></p>

<div align="center">

# web-perf-audit-skill

<p align="center">
  基于 Google Lighthouse 的 Web 性能体检 Agent Skill 与本地规则引擎<br/>
  把「网站慢」拆成 68 条带指标、带证据、带收益区间与验证方式的具体条目
</p>

[![skills.sh](https://skills.sh/b/gtopia/web-perf-audit-skill)](https://skills.sh/gtopia/web-perf-audit-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Standard-green)](https://agentskills.io)
[![Node 22+](https://img.shields.io/badge/Node-22%2B-brightgreen)](https://nodejs.org/)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)

</div>

---

## 为什么需要它

一条 Lighthouse 分数回答不了「到底该先改什么、改完能快多少、怎么证明没回退」。本 Skill 把性能体检拆成 **68 个唯一 `WPERF-*` 检查项（九大类）**，按「本地 Lighthouse 多次冷缓存采样 → 轻量 HTTP/DOM 探针补盲 → 规则判读 → AI 根因归因与修复处方」四层执行，给出：

- 逐项证据（具体 URL、选择器、请求字节、耗时、响应头）与代码级修复动作
- **每条建议绑定指标、预期收益区间与验证方式**，不承诺确定数值
- 结论先行、按 `Blocker → Critical → High → Medium → Low` 与影响×成本排序的整改清单
- 诚实边界：实验室数据与 CrUX 真实用户数据严格分离，INP 仅取真实用户；无数据标 `unknown`，不把 `unknown` 算成 `pass`
- 复检 `diff` 与棘轮门禁：同口径对比 p75，核心指标回退即阻断

> 体检结论与收益区间均为实验室口径与内部经验估计，不代表真实用户体感，也不替代 Lighthouse / WebPageTest 的权威数据。

## 核心能力

| 能力 | 说明 |
|---|---|
| **68 项单一事实源** | `references/checks.json` 定义九大类 68 个唯一 `WPERF-*` ID，脚本与报告共用，出厂机检校验无遗漏无重复、判定器全覆盖 |
| **免费无配额的本地采集** | `scripts/collect.mjs` 程序化调用本地 Lighthouse 13，冷缓存多轮采样输出 p50/p75；不依赖在线 API，不消耗云端配额 |
| **HTTP/DOM 探针补盲** | `scripts/probe.py` 仅用 Python 标准库实测重定向链、压缩与缓存头、静态资源 Cookie、阻塞脚本、资源提示、图片宽高/格式、`@font-face` 声明、DOM 规模；默认拒绝私有地址并限流 |
| **AI 证据包交接** | `ai-bundle.json` 输出核心指标、失败项、证据与资源画像；Agent 聚合成少数根因簇，按 `ai-analysis.json` 契约回写并渲染最终报告 |
| **双格式交付** | `体检报告.md`（技术版）、`整改清单.md`（逐条 Issue 化）、`体检报告.html`（自包含单文件，可作运营版） |
| **复检与棘轮** | `scripts/compare.py` 校验口径一致性、输出指标前后 p75 与问题消长，含 50ms 噪声地板与 CLS 零基线绝对阈值，`--strict` 回归即 exit 1 |

## 快速开始

### 1. 安装为 Agent Skill

本 Skill 基于开放的 [Agent Skills](https://agentskills.io) 协议，可在 Claude Code、Codex、Cursor、Trae、WorkBuddy、Gemini CLI、Cline、OpenCode 等兼容 Agent 中运行。

**方式一：直接让 Agent 安装（最省事，跨 runtime）**

打开你正在用的 Agent，把下面这句发给它：

```text
帮我安装这个 skill：https://github.com/gtopia/web-perf-audit-skill
```

Agent 会按自身技能目录约定完成安装。

**方式二：用 `skills` CLI 安装（推荐，可精确指定 Agent）**

```bash
npx skills add gtopia/web-perf-audit-skill
```

默认自动识别当前 Agent；需要指定目标时加 `-a / --agent` 参数（可一次传多个，`*` 表示全部；配合 `-g` 装到用户级、`-y` 免交互）：

```bash
npx skills add gtopia/web-perf-audit-skill -a claude-code
npx skills add gtopia/web-perf-audit-skill -a codex cursor
npx skills add gtopia/web-perf-audit-skill -a '*' -g -y
```

常用 Agent 的 `-a` 标识与用户级技能目录：

| Agent | `-a` 参数 | 用户级技能目录 |
|---|---|---|
| Claude Code | `claude-code` | `~/.claude/skills/` |
| Codex | `codex` | `~/.agents/skills/` |
| Cursor | `cursor` | `~/.agents/skills/` |
| Gemini CLI | `gemini-cli` | `~/.agents/skills/` |
| GitHub Copilot | `github-copilot` | `~/.agents/skills/` |
| Cline | `cline` | `~/.agents/skills/` |
| Windsurf | `windsurf` | `~/.agents/skills/` |
| OpenCode | `opencode` | `~/.agents/skills/` |
| Trae（国际版） | `trae` | `~/.trae/skills/` |
| Trae CN（国内版） | `trae-cn` | `~/.trae-cn/skills/` |

Trae 用户注意区分版本：国际版用 `-a trae`，国内版用 `-a trae-cn`。更多 Agent 见 [skills CLI 支持列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)；单 Skill 仓库无需再加 `--skill`。

**方式三：手动复制到技能目录**

```bash
# 仓库根目录即 Skill 目录，克隆到用户级技能目录
git clone https://github.com/gtopia/web-perf-audit-skill.git ~/.agents/skills/web-perf-audit-skill

# 或在本仓库根目录直接复制
cp -R . ~/.agents/skills/web-perf-audit-skill
# 或项目级共享
cp -R . .agents/skills/web-perf-audit-skill
```

之后可显式调用 `$web-perf-audit-skill`，或直接用自然语言触发：

> $web-perf-audit-skill 请给 https://example.com 做一次完整的性能体检，输出详细报告和整改方案。  
> $web-perf-audit-skill 这个页面 LCP 特别慢，帮我定位根因并按收益排序给修复处方。  
> $web-perf-audit-skill 优化前后怎么对比，怎么防止性能回退？

`description` 采用窄触发设计：只在性能体检、Core Web Vitals、LCP/INP/CLS、首屏慢、包体积、长任务、性能整改与复检对比等场景激活，不在一般 SEO、AdSense 政策或纯编程问题上自动触发。

### 2. 准备运行环境

**无需手动预装 Lighthouse**：`lighthouse` 与 `chrome-launcher` 声明在仓库根目录的 `package.json` 中，`collect.mjs` 首次检测到缺失时会自动按该文件安装（`npm install --ignore-scripts --no-audit --no-fund`，Skill 目录只读时回退到 `~/.cache/web-perf-audit-skill`）。本仓库不打包其源码。

离线或受限环境可关闭自动安装并手动安装：

```bash
WPERF_NO_AUTO_INSTALL=1 python3 scripts/run_audit.py --url https://example.com --out-dir ./audit
# 或预先手动安装
npm install
```

需要 **Node 22+**、**Python 3.9+** 与本机 **Google Chrome / Chromium**（浏览器需自行安装，非默认路径时设置 `CHROME_PATH`）。可选接入 CrUX 真实用户数据时设置 `PSI_API_KEY` 并加 `--crux`。

### 3. 直接运行体检

```bash
python3 scripts/run_audit.py --url https://example.com --out-dir ./audit --runs 3
```

产出 `collect.json`、`probe.json`、`findings.json`（68 项逐条判定）与 `ai-bundle.json`。随后由 Agent 读 `ai-bundle.json` 写 `ai-analysis.json` 并渲染最终三份报告：

```bash
python3 scripts/analyze.py --findings ./audit/findings.json \
  --collect ./audit/collect.json --probe ./audit/probe.json \
  --ai-analysis ./audit/ai-analysis.json --out-dir ./audit
```

优化后在同一口径复检并跑棘轮门禁：

```bash
python3 scripts/compare.py --before ./audit/findings.json --after ./audit2/findings.json \
  --before-collect ./audit/collect.json --after-collect ./audit2/collect.json \
  --out ./diff.md --strict
```

常用参数：

| 参数 | 适用脚本 | 说明 |
|---|---|---|
| `--url` | `run_audit.py` / `collect.mjs` / `probe.py` | 目标 URL，任意内页保留为目标页 |
| `--runs` | `run_audit.py` / `collect.mjs` | 冷缓存采样轮次（默认 3，严格结论用 10） |
| `--form-factor` | `run_audit.py` / `collect.mjs` / `probe.py` | `mobile`（默认）或 `desktop`，须在报告中声明 |
| `--crux` | `run_audit.py` / `probe.py` | 用 `PSI_API_KEY` 获取 CrUX p75 真实用户数据 |
| `--control-url` | `run_audit.py` / `probe.py` | 同链路测对照站，识别本机代理/跨境网络偏差 |
| `--allow-private` | `run_audit.py` / `probe.py` | 仅用于本地测试页，放行私有/回环地址 |
| `--ai-analysis` | `analyze.py` | AI 根因簇与修复处方 JSON（契约见 `references/report-template.md`） |
| `--strict` | `compare.py` | 核心指标回退超过容差与噪声地板时 exit 1 |

### 4. 报告结构

`体检报告.md` 固定七段：结论先行（核心瓶颈 Top 3 + 本周三件事 + 口径声明）→ 体检概览（核心指标 p50/p75、规则统计、资源画像）→ 根因簇与修复处方 → 68 项问题明细表 → 优先级与排期 → 待确认项与边界 → 复检与棘轮。`体检报告.html` 与之一致，自包含无外链，可直接分享给非技术同事。

## 项目结构

```text
web-perf-audit-skill/          # 仓库根目录即 Skill 目录
├── SKILL.md                      # 核心运行手册：窄触发、运行纪律、问题路由、5 步工作流
├── README.md / README_EN.md      # 中英文说明
├── LICENSE                       # MIT（附 Apache-2.0 第三方依赖声明）
├── CONTRIBUTING.md               # 贡献指南
├── VERIFICATION.md               # 出厂验证方法与实测摘要
├── CHANGELOG.md                  # 更新日志
├── .gitignore                    # 排除 node_modules、生成产物与本地数据
├── package.json                  # 运行时依赖声明（lighthouse / chrome-launcher）
├── references/
│   ├── checks.json               # 68 项 WPERF-* 单一事实源（脚本判读用）
│   ├── checks.md                 # 68 项人审清单与修复处方索引
│   ├── methodology.md            # 三档测量口径、分级、收益区间与棘轮纪律
│   ├── report-template.md        # 报告结构与 ai-analysis.json 契约
│   ├── glossary.md               # 指标与术语表
│   └── usage-prompts.md          # 调用模板
├── scripts/
│   ├── run_audit.py              # Pass 1 一键编排
│   ├── collect.mjs               # 本地 Lighthouse 多轮冷缓存采集
│   ├── probe.py                  # HTTP/DOM 静态探针（标准库）
│   ├── analyze.py                # 规则判读与 Markdown/HTML 报告渲染
│   ├── compare.py                # 复检 diff 与棘轮门禁
│   ├── generate_release_notes.py # 按 commit 自动生成 Release Notes
│   └── quality_check.py          # 必备件、68 项完整性与公开信息机检
├── examples/
│   ├── make_fixtures.py          # 生成劣化站 / 优化站两个本地样例
│   └── ai-analysis.sample.json   # AI 归因完整示例
├── evals/
│   └── evals.json                # 3 组场景断言
├── assets/
│   └── report.html.tpl           # 单文件 HTML 报告模板
└── .github/workflows/
    ├── ci.yml                    # CI：机检 + 样例站端到端验证
    └── release.yml               # 标签触发：校验版本、生成并发布 GitHub Release
```

## 本地验证

```bash
# 1. 必备件、68 项唯一 ID、判定器覆盖与公开信息机检
python3 scripts/quality_check.py

# 2. 生成劣化站与优化站样例到临时目录（不改动仓库）
python3 examples/make_fixtures.py --out /tmp/wperf-fixtures

# 3. 启动静态服务并运行一键体检 + AI 归因示例 + 复检对比
cd /tmp/wperf-fixtures/slow-site && python3 -m http.server 8766 --bind 127.0.0.1 &
cd /tmp/wperf-fixtures/fast-site && python3 -m http.server 8767 --bind 127.0.0.1 &
python3 scripts/run_audit.py --url http://127.0.0.1:8766 --out-dir /tmp/wperf-before --runs 2 --allow-private
python3 scripts/analyze.py --findings /tmp/wperf-before/findings.json \
  --collect /tmp/wperf-before/collect.json --probe /tmp/wperf-before/probe.json \
  --ai-analysis examples/ai-analysis.sample.json --out-dir /tmp/wperf-before
python3 scripts/run_audit.py --url http://127.0.0.1:8767 --out-dir /tmp/wperf-after --runs 2 --allow-private
python3 scripts/compare.py --before /tmp/wperf-before/findings.json --after /tmp/wperf-after/findings.json \
  --before-collect /tmp/wperf-before/collect.json --after-collect /tmp/wperf-after/collect.json \
  --out /tmp/wperf-diff.md
```

详细验证结果、对照评测与已知局限见 [VERIFICATION.md](VERIFICATION.md)。

## 技术依据

- [Google Lighthouse](https://github.com/GoogleChrome/lighthouse) — 本地指标采集与审计/insight 证据
- [Web Vitals](https://web.dev/articles/vitals) — LCP / INP / CLS 阈值口径
- [Chrome User Experience Report (CrUX)](https://developer.chrome.com/docs/crux) — 可选真实用户 p75
- [PageSpeed Insights API](https://developers.google.com/speed/docs/insights/v5/get-started) — CrUX 回退数据源与配额说明

规则阈值与预期收益区间属行业经验内部口径，会随设备、网络与页面结构变化；如与 Google 官方文档冲突，以官方文档为准。

## 边界与免责

- 只做诊断与方案，不替用户重写前端、不修改线上页面、不部署、不请求或保存 Cookie / 后台密码 / API 密钥。
- 探针只发 GET，默认拒绝私有/回环地址，遇 403/429/验证码停手并标 `unable`；第三方脚本黑盒标「需验证」。
- 实验室数据为模拟估算，不等于真实设备实测；移动端结论须注明目标机型与网络，禁止桌面端外推。
- CrUX 仅在提供 `PSI_API_KEY` 且站点有流量时可得；无数据标 `unknown`，绝不拿 Lighthouse 分数冒充真实用户数据。
- 收益为区间估计且不承诺确定数值；不保证修复后达到任何分数或业务指标。

## 第三方依赖与许可

本仓库自有代码与文档采用 [MIT](LICENSE)，但运行时调用的 `lighthouse` 与其传递依赖 `chrome-launcher` 为 **Apache-2.0（Copyright Google LLC）**，由使用者自行通过 npm 安装，仓库不打包、不分发、不修改其源码，因此不构成对 Apache-2.0 代码的再授权。若将 Lighthouse 源码 vendor 进本仓库，则相关文件须保留 Apache-2.0 许可与 NOTICE，不得改为 MIT。`Lighthouse`、`Chrome` 为 Google 商标，本项目的 MIT 许可不授予商标使用权，也不代表 Google 官方背书。

## 贡献

欢迎 Issue 与 PR，请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可

[MIT](LICENSE) © 2026 秋池(https://github.com/gtopia)
