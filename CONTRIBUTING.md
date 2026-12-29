# 贡献指南 · Contributing

欢迎提交 Issue 与 Pull Request，共同维护这份 Web 性能体检 Skill。

## 贡献前须知

- 所有指标阈值以 [Web Vitals](https://web.dev/articles/vitals) 与 Google 官方文档为准；内部收益区间、经验阈值须明确标注为「内部口径」，不得写成官方承诺。
- 报告中「实验室数据」与「真实用户数据」必须分离；无 CrUX/RUM 数据时标 `unknown`，不把 `unknown` 算成 `pass`，不臆造数值。
- 每条建议须绑定指标、证据、根因、优化动作、预期收益区间与验证方式；收益给区间，不承诺确定数值。
- 不接收绕过限流、绕过访问控制、针对私有地址探测或伪造测量结果的内容。
- 提交内容不要包含私有站点数据、账号信息、Cookie 或 API 密钥。

## 开发环境

需要 Node 22+、Python 3.9+ 与本机 Chrome。`collect.mjs` 会在首次采集时按根目录 `package.json` 自动安装 `lighthouse`/`chrome-launcher`；离线环境可设 `WPERF_NO_AUTO_INSTALL=1` 并手动预装：

```bash
npm install
python3 scripts/quality_check.py
```

自动安装使用 `--ignore-scripts` 降低供应链风险；Skill 目录不可写时回退到 `~/.cache/web-perf-audit-skill`。修改 `package.json` 依赖后请确认自动安装与手动安装两条路径均可正常运行。

机检覆盖：frontmatter 与触发语、篇幅与本机绝对路径、68 项唯一 ID 完整性与判定器覆盖、开源必备件、README 与许可声明、公开信息 hygiene。有 `✗` 时退出码为 1。

## 端到端验证

```bash
python3 examples/make_fixtures.py --out /tmp/wperf-fixtures
cd /tmp/wperf-fixtures/slow-site && python3 -m http.server 8766 --bind 127.0.0.1 &
cd /tmp/wperf-fixtures/fast-site && python3 -m http.server 8767 --bind 127.0.0.1 &

python3 scripts/run_audit.py --url http://127.0.0.1:8766 --out-dir /tmp/wperf-before --runs 2 --allow-private
python3 scripts/analyze.py --findings /tmp/wperf-before/findings.json \
  --collect /tmp/wperf-before/collect.json --probe /tmp/wperf-before/probe.json \
  --ai-analysis examples/ai-analysis.sample.json --out-dir /tmp/wperf-before
python3 scripts/run_audit.py --url http://127.0.0.1:8767 --out-dir /tmp/wperf-after --runs 2 --allow-private
python3 scripts/compare.py --before /tmp/wperf-before/findings.json --after /tmp/wperf-after/findings.json \
  --before-collect /tmp/wperf-before/collect.json --after-collect /tmp/wperf-after/collect.json \
  --out /tmp/wperf-diff.md --strict
```

预期：劣化站 LCP 显著超标且失败规则 ≥25 项；优化站 LCP 与失败规则数显著下降；复检 diff 正确识别已修复项且不误报回退。

## 常见改动怎么落点

| 改动 | 文件 |
|---|---|
| 新增/修改检查项、严重程度、收益区间 | `references/checks.json`（唯一事实源，同步生成 `checks.md`）；保持 68 个唯一 ID，并在 `scripts/analyze.py` 注册对应 evaluator |
| 调整采集口径、采样轮次或命令行参数 | `scripts/collect.mjs`、`scripts/probe.py`、`scripts/run_audit.py`，并同步 `SKILL.md` 与 `README.md` |
| 调整判读、报告结构或 AI 归因契约 | `scripts/analyze.py`、`references/report-template.md`、`assets/report.html.tpl` |
| 调整棘轮容差或噪声地板 | `scripts/compare.py`、`references/methodology.md` |
| 增加样例信号 | `examples/make_fixtures.py`，不向仓库提交大体积二进制资源 |
| 修正官方文档链接 | `references/checks.json`、`references/methodology.md`、`README.md` |

## PR 检查清单

- [ ] `python3 scripts/quality_check.py` 为 `0 ✗ / 0 !`
- [ ] 68 个 `WPERF-*` ID 仍唯一且无遗漏，每个 evaluator 在 `scripts/analyze.py` 有实现
- [ ] 新规则在样例站或自建本地测试站上验证过
- [ ] 改动了中文文档时，同步更新 `README_EN.md` 对应段落
- [ ] 未在仓库中打包 `node_modules/`、`lighthouse` 源码或任何私有站点数据

## 提交信息与发布

推荐用动词开头、一句话说清改了什么；可选 Conventional Commits 前缀：`feat:` / `fix:` / `docs:` / `perf:` / `refactor:` / `ci:` / `chore:` / `test:`。

发布流程（`.github/workflows/release.yml` 自动创建 GitHub Release）：

1. 同步更新 `SKILL.md` frontmatter 的 `version`、`package.json` 的 `version`、`CHANGELOG.md` 与 `VERIFICATION.md`，提交至 `main`。
2. 运行 `python3 scripts/quality_check.py`、`python3 scripts/generate_release_notes.py --self-test` 与端到端验证。
3. 打稳定 semver 标签并推送：`git tag v1.0.0 && git push origin v1.0.0`。
4. Release 工作流校验标签在 `main` 上且与两处版本号一致、机检与发布说明自测通过后，按 commit 生成 Release Notes 并创建 GitHub Release；已有自动生成说明的 Release 会被刷新，手工编辑过的说明不会被覆盖。
5. 也可在 Actions 中手动触发 `Release` 工作流并指定已有稳定标签，用于补建或刷新 Release。
