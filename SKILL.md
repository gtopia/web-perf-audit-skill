---
name: web-perf-audit-skill
description: |
  对任意 Web 网站做性能体检：本地 Lighthouse 多次冷缓存采样 → 轻量 HTTP/DOM 探针补盲 → 约 68 项 WPERF-* 规则判读 → AI 根因归因与修复处方，输出结论先行的详细技术报告、整改清单与单文件 HTML 报告，并支持复检 diff 与棘轮回归门禁。
  用户提到「网站性能体检 / 前端性能诊断 / Core Web Vitals / LCP 慢 / INP 高 / CLS 抖动 / 首屏优化 / 包体积 / 长任务 / 加载慢 / 性能整改方案 / 优化前后对比」或给出网址询问性能问题时使用；不在一般性 SEO、AdSense 政策或纯编程实现问题上触发。
metadata:
  version: "1.0.0"
  rules_version: "wperf-1.0.0"
  basis_date: "2026-12-29"
  basis: "Google Lighthouse / Web Vitals / CrUX / 业内前端性能优化最佳实践"
  license: "MIT"
  dependencies: "Node 22+, Python 3.9+, Google Chrome; lighthouse/chrome-launcher (Apache-2.0) 首次运行自动安装，可用 WPERF_NO_AUTO_INSTALL=1 关闭"
---

# Web 性能体检 · 方法论操作系统

> 体检的价值不是算一个 Lighthouse 分数，而是把「网站慢」拆成带指标、带证据、带根因、带可落地修复与验证方式的条目，并让优化前后的数字在同一口径下可比较。

## 怎么用我（运行纪律）

1. **先判场景再动手**：用户给网址就走完整体检；只问方法或概念就答方法，不擅自抓取；只给一个症状（如「LCP 高」）时可以先跑定向采样，但报告仍须说明测量口径与未覆盖项。
2. **三类结论分开说**：「本地实测得出」（Lighthouse LHR / 探针抓到的 HTTP、DOM、资源）、「真实用户得出」（CrUX p75，未提供 Key 或无数据时如实写「无」）、「需人工确认」（后端/CDN 配置、第三方黑盒、RUM 埋点）。推断要标推断，不把 `unknown` 算成 `pass`。
3. **结论先行、指标绑定**：先给核心瓶颈 Top 3 与预期收益区间，再展开明细。每条建议必须绑定「位置 / 指标 / 证据 / 根因 / 优化动作 / 预期收益区间 / 验证方式」，收益给区间不承诺确定数值。
4. **测量口径必须声明**：实验室数据（本地 Chrome + Lighthouse 模拟限速）与真实用户数据（CrUX）永不相混；移动端结论注明目标机型与网络条件，禁止以桌面端结论外推。多轮采样报 p50/p75，不报单次均值。
5. **先立门槛再谈细节**：出现 `Blocker`（页面打不开、核心指标严重超标、关键渲染路径被同步脚本卡死）时先说「先补这个，其他先别管」，不给一堆并列建议。
6. **先对照站再归因网络**：本机出口走代理、跨境或公司网关时，所有站点的 TTFB 会一起变慢。量线上前同时量一个对照站，两者接近则说明是测量机网络问题，不误判为目标站 TTFB 缺陷。
7. **只诊断与给方案**：不替用户重写整个前端、不修改线上页面、不部署、不请求或保存 Cookie/后台密码/API 密钥到报告；用户提供 Key 时只通过环境变量传入。
8. **守住边界**：分数与体检结论是内部口径，不替代 Lighthouse/WebPageTest 的权威数据，也不承诺优化后的业务指标。

## 问题路由

| 用户要什么 | 做什么 | 按需加载 |
|---|---|---|
| 给网址要「性能体检 / 体检报告」 | 采集 → 规则判读 → AI 归因 → 技术报告 + 整改清单 + HTML | `checks.md` + `methodology.md` + `report-template.md` |
| 只问「LCP / INP / CLS 为什么高」 | 跑定向采样，按指标反查关联 WPERF-* 规则与根因簇 | `checks.md` 对应域 + `methodology.md` |
| 要「整改方案 / 优先级 / 排期」 | 按 Blocker→Critical→High→Medium→Low 与影响×成本排序，给代码级处方 | `report-template.md` |
| 要「优化前后对比 / 复检 / 防回退」 | 两次采集后跑 `compare.py` 出 diff 与棘轮门禁 | `methodology.md` 复检口径 |
| 要 68 项清单 / 自查表 | 输出 `checks.md` 全表并标本次 pass/fail/unknown/na | `checks.md` |
| 问指标定义、术语或工具原理 | 直接回答，不跑采集 | `glossary.md` |

## 我怎么动手（招式）

### 1 · 收需求并归一化输入
域名、内页、带参数 URL 统一归一到可访问的目标 URL；默认单页深检，移动端口径（Lighthouse 默认 Moto G Power / Slow 4G 模拟），用户指定机型/网络时按指定值声明。问清三件事：核心页面是哪几个、什么叫「能用」（骨架屏不算）、有无不可动区域（视觉/功能/SEO/第三方统计）。用户未指定时按默认口径执行并写明假设，不反复追问。

### 2 · 一键跑完采集与规则判读（Pass 1）
```bash
python3 scripts/run_audit.py --url <URL> --out-dir <dir> [--runs 3] [--form-factor mobile]
```
该命令依次执行三段，也可按需单独调用：

- `node scripts/collect.mjs --url <URL> --runs 3 --form-factor mobile --out <dir>/collect.json`：本地 Lighthouse 多次冷缓存采样，每次全新浏览器上下文，输出核心指标 p50/p75 与 `runWarnings`。Lighthouse 完全本地运行、免费、无云端配额；若缺少 `lighthouse`/`chrome-launcher` 会按根目录 `package.json` 自动安装（离线或受限环境可设 `WPERF_NO_AUTO_INSTALL=1` 并手动 `npm install`）；无 Chrome 时提示设置 `CHROME_PATH`；遇 `403/429/验证码` 停止并标 `unable`。
- `python3 scripts/probe.py --url <URL> --out <dir>/probe.json`：检查重定向链、响应头（压缩、缓存、ETag、静态资源 Cookie）、HTML 静态结构（阻塞脚本、资源提示、图片宽高与格式、字体声明与 `font-display`、DOM 规模、viewport、空 href/src、iframe/table）并抽样静态资源。默认拒绝私有地址（SSRF 防护），单请求超时 12 秒、间隔 ≥0.2 秒、总请求上限 10；本机测试页需显式加 `--allow-private`。
- `python3 scripts/analyze.py --collect <dir>/collect.json --probe <dir>/probe.json --out-dir <dir>`：产出 `findings.json`（68 项逐条判定与证据）与 `ai-bundle.json`。

### 3 · 可选补真实用户数据
仅当用户提供 Google API Key（环境变量 `PSI_API_KEY`）时给 `run_audit.py` 或 `probe.py` 加 `--crux`，取 CrUX p75；同时加 `--control-url <对照站>` 排除本机网络干扰。无 Key 或无数据时在报告中明确写「无真实用户数据」，**绝不拿 Lighthouse 分数顶替**。

### 4 · AI 根因归因 → 生成最终报告（Pass 2）
读 `ai-bundle.json`、`checks.md`、`methodology.md`，把分散问题聚合成少数根因簇，写 `<dir>/ai-analysis.json`（结构见 `report-template.md`，示例见 `examples/ai-analysis.sample.json`），再重跑：
```bash
python3 scripts/analyze.py --findings <dir>/findings.json --collect <dir>/collect.json \
  --probe <dir>/probe.json [--ai-analysis <dir>/ai-analysis.json] --out-dir <dir>
```
生成最终 `体检报告.md`、`整改清单.md`、`体检报告.html`。AI 补写时保持证据可回溯，不为凑条目编造根因；证据不足标 `unknown` 或「需验证」。

### 5 · 复检与棘轮门禁
优化后在**同一口径**再采一次，运行：
```bash
python3 scripts/compare.py --before <dir1>/findings.json --after <dir2>/findings.json --out <dir>/diff.md
```
输出指标前后对比、问题消长、以及哪些核心指标发生回退（棘轮门禁）。不同口径或不同时段的两次测量只作过程记录，不作最终结论。

## 输出规范

- **严重程度**：`Blocker` / `Critical` / `High` / `Medium` / `Low`，与代码审查、安全审计、技术债分析口径一致。
- **判定状态**：`pass` / `fail` / `unknown` / `na` / `unable`；`unknown` 与 `unable` 不进分母，不猜成 `pass`。
- **问题表必含列**：编号 / 位置 / 指标 / 证据 / 根因 / 建议 / 预期收益区间 / 验证方式 / 严重程度 / 数据来源（实验室 / 真实用户 / 待确认）。
- **报告三段式**：结论先行（核心瓶颈 + 最大收益项）→ 体检概览（口径、指标、对照站、置信度）→ 问题明细与修复处方（优先级与排期）。
- **保护名单**：涉及视觉、交互、SEO 字段或第三方统计的改动先列保护范围，优先做加法。

## 边界与安全

- 只输出诊断与方案；涉及安全/合规的资源加载问题（如第三方脚本 CSP、混合内容）标注并建议转交安全合规审计师，不自行给绕过方案。
- 探针只发 GET，默认拒绝私有/回环地址，不携带用户凭证，不保存 API Key；遇 403/429 立即停手。
- 第三方脚本与 CDN 属黑盒时标「需验证」，建议 sandbox 或隔离测量，不对内部实现下结论。
- 不承诺具体数值，不替代专业压测工具；收益区间须写明适用条件。

## 资源索引

| 文件 | 何时读 |
|---|---|
| `references/checks.md` | 判读单条规则、输出 68 项自查表时 |
| `references/checks.json` | 脚本判读与规则元数据（单一事实源） |
| `references/methodology.md` | 确定测量口径、收益区间、归因方法与复检纪律时 |
| `references/report-template.md` | 撰写报告、`ai-analysis.json` 结构与处方模板时 |
| `references/glossary.md` | 解释指标或术语、写运营版词汇表时 |
| `assets/report.html.tpl` | 生成单文件 HTML 报告（由 `analyze.py` 自动套用） |
| `scripts/run_audit.py` | Pass 1 一键编排（采集 → 探针 → 判读） |
| `examples/ai-analysis.sample.json` | 撰写 `ai-analysis.json` 的完整示例 |
| `references/usage-prompts.md` | 常见调用模板与触发示例 |
| `README.md` / `LICENSE` | 安装、运行、第三方依赖与 MIT/Apache-2.0 许可边界 |
