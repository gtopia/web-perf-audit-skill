# 出厂验证报告 · web-perf-audit-skill

> 记录本 Skill 的验证方法、实测结果与已知局限。所有性能结论均为实验室口径与内部经验估计，不代表真实用户体感。

## 结构与脚本实测

| 检查 | 方法 | 结果 |
|---|---|---|
| 必备件与完整性 | `python3 scripts/quality_check.py` | 0 ✗ / 0 ! |
| 68 项清单 | 从 `references/checks.json` 单一事实源解析 | 68 个唯一 `WPERF-*` ID，无遗漏无重复；`scripts/analyze.py` 中 68 个 evaluator 全覆盖 |
| 采集（劣化站） | `examples/make_fixtures.py` 生成 `slow-site`，本地 HTTP 服务 + `run_audit.py --runs 3` | Lighthouse 13.9.1 移动模拟，性能分 72，LCP p75 21.45s、FCP 2.25s、CLS 0.060；fail 33 / pass 24 / unknown 9 / na 2 |
| 报告渲染 | `analyze.py --ai-analysis examples/ai-analysis.sample.json` | 生成 `体检报告.md`、`整改清单.md`、`体检报告.html`，无未替换占位符，结论先行 + 4 个根因簇 + 68 项明细 |
| 采集（优化站） | 本地 `fast-site` 同口径复测 | 性能分 99，LCP 903ms、FCP 753ms、CLS 0；失败规则 33 → 9 |
| 复检 diff 与棘轮 | `compare.py --strict` 对比劣化站与优化站 | 正确识别已修复 19 项、新增 0 项；反向对比触发回退阻断（exit 1）；50ms 噪声地板消除 TTFB 1→2.5ms 误报，0.01 CLS 绝对阈值修复 0→0.060 漏报 |

## 场景验证（带 Skill vs 基线）

按 skill-creator 流程，在 3 组真实任务上做带 Skill 与不带 Skill 的对照，每组 6 条客观断言：

| 场景 | 带 Skill | 不带 Skill | 增量 |
|---|---:|---:|---:|
| 完整性能体检与三份报告 | 100% (6/6) | 100% (6/6) | +0pp |
| LCP 根因定位与收益排序处方 | 100% (5/5) | 100% (5/5) | +0pp |
| 复检与棘轮门禁方案及演示 | 100% (5/5) | 100% (5/5) | +0pp |
| **平均** | **100% (18/18)** | **100% (18/18)** | **+0pp** |

**分析**：断言偏重报告质量与口径纪律，能力较强的基线 Agent 同样可以达到，因此区分度有限；其中「引用 ≥20 条 WPERF-* 编号」一项因基线 Agent 读取了同一工作区中的 `checks.json` 而失去区分度，后续迭代应换用更严格的确定性产物断言。带 Skill 的定性优势在于：确定性 68 项 `findings.json`、统一 `ai-analysis.json` 契约与 HTML 模板、一键 `run_audit.py` / `compare.py` 流水线及棘轮噪声处理，而基线需临时自写测量与门禁脚本且口径各异。评测耗时与 token 数据未从并行 Agent 通知中采集，故不做效率结论。

## 已知局限（诚实申报）

- 场景验证基于本地劣化/优化样例站，未对真实线上站点做双盲人工审核；实验室指标为 Lighthouse Lantern 模拟估算，不等于真实设备实测。
- 无 `PSI_API_KEY` 或低流量站点无 CrUX 数据时，真实用户项一律标 `unknown`；收益区间为实验室推断，需上线后用 RUM p75 复核。
- INP 需真实交互采集，实验室仅提供 TBT 与 `inp-breakdown-insight` 作为代理指标。
- 探针只发 GET，默认拒绝私有/回环地址，单请求超时 12 秒、总请求上限 10；不执行 JS，不测点击交互与登录态页面；第三方脚本黑盒标「需验证」。
- AI 根因归因由 Agent 按 `ai-bundle.json` 完成，跨模型/跨次可能波动；规则判读部分确定性更高。
- 预期收益区间、资源字节阈值与噪声地板属行业经验内部口径，不是 Google 官方公开标准。

## 许可核验

- 本仓库自有代码与文档为 MIT（见 `LICENSE`）。
- `lighthouse` 与 `chrome-launcher` 为 Apache-2.0，由使用者通过 npm 单独安装，仓库不包含 `node_modules/`、不打包其源码，也不对其重新授权；`LICENSE` 与 `README` 均已声明来源与商标边界。
