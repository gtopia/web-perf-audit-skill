# 调用模板（以 Codex 为例）

## 触发方式

安装到 `~/.agents/skills/` 或 `.agents/skills/` 并重启 Codex 后，有两种方式：

- **显式调用**：在提示词开头写 `$web-perf-audit-skill`，或在 CLI 中运行 `/skills` 选择该技能。
- **隐式触发**：任务描述与 `SKILL.md` 的 `description` 匹配时（如「性能体检」「LCP 慢」「Core Web Vitals」「首屏优化」「性能回退」），Agent 自动选择该技能。

下面的模板均可直接复制：前面加上 `$web-perf-audit-skill` 即为显式调用；省去前缀时，Agent 按描述自动匹配。其他兼容 Agent Skills 的运行时请按其各自的显式调用语法替换前缀。

## 完整性能体检

```text
$web-perf-audit-skill 请给 https://example.com 做一次完整的 Web 性能体检：
1. 本地 Lighthouse 冷缓存多轮采样 + HTTP/DOM 探针，产出 68 项 WPERF-* 逐条判定；
2. 结论先行，按指标绑定证据、根因、预期收益区间与验证方式；
3. 输出 体检报告.md、整改清单.md、体检报告.html；
4. 严格区分实验室与真实用户数据，无 CrUX 数据时如实标注，不臆造数值。
```

## 单一指标定位

```text
$web-perf-audit-skill 这个页面 https://example.com 的 LCP 特别慢，
帮我定位根因并按预期收益排序给出修复处方和验证方式，
顺便说明实验室结论和真实用户数据之间的差别。
```

## 本地样例演示（无需目标站点）

```text
$web-perf-audit-skill 先用 examples/make_fixtures.py 生成劣化站与优化站两个本地样例，
各跑一遍体检，让我看看报告差别以及 compare.py 复检 diff 怎么工作。
```

## 复检与防回退

```text
$web-perf-audit-skill 这是上次体检目录 /path/to/before，现在复检 https://example.com，
用同口径对比 p75、列出已修复/新增/仍存在项，并检查核心指标是否触发棘轮回退。
```

## 只要方法咨询（不抓站）

```text
$web-perf-audit-skill 不用抓站，请解释 Lighthouse 本地运行和 PageSpeed Insights API 的配额差异，
以及为什么 INP 不能用实验室 TBT 直接替代。
```
