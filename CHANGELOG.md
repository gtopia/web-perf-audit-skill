# 更新日志

本项目的重要变更记录如下。

## 1.0.0（2026-12-29）

### 新增

- 混合分层体检架构：本地 Lighthouse 多次冷缓存采样 + 轻量 HTTP/DOM 探针 + 68 项 `WPERF-*` 规则目录 + AI 根因归因与修复处方，PSI/CrUX 仅作可选真实用户数据补充。
- 九大类共 68 项 `WPERF-*` 检查清单，以 `references/checks.json` 为单一事实源，脚本与报告共用，出厂机检校验唯一 ID 与判定器覆盖。
- `scripts/run_audit.py` 一键 Pass 1 编排、`scripts/collect.mjs`（Lighthouse 13 程序化多轮采样，首次运行按 `package.json` 自动安装缺失依赖，`WPERF_NO_AUTO_INSTALL=1` 可关闭，只读目录回退用户缓存）、`scripts/probe.py`（SSRF 防护与限流探针）、`scripts/analyze.py`（归并判读与 Markdown/HTML 报告）、`scripts/compare.py`（复检 diff 与棘轮门禁，含 50ms 噪声地板与 CLS 零基线绝对阈值）。
- 核心 `SKILL.md`：窄触发描述、运行纪律、问题路由与 5 步工作流，严格区分实验室与真实用户数据、收益给区间、不臆造数值。
- 参考资料集：规则目录、方法论、报告模板与 `ai-analysis.json` 契约、术语表、调用模板。
- 样例与出厂验证：`examples/make_fixtures.py` 生成劣化站/优化站两个本地样例、`scripts/quality_check.py` 机检、`VERIFICATION.md` 实测摘要与已知局限、GitHub Actions CI。
- 中英文文档（`README.md`、`README_EN.md`）、MIT `LICENSE`（附 Apache-2.0 第三方依赖声明）、`CONTRIBUTING.md` 与 `.gitignore`。
- 自动发布：`.github/workflows/release.yml` 在稳定 semver 标签推送时校验版本与机检、生成 Release Notes 并创建/刷新 GitHub Release；`scripts/generate_release_notes.py` 按 commit 分类汇总并附 CHANGELOG 版本亮点。
