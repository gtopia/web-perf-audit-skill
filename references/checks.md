# WPERF-* 性能体检规则目录

> 单一事实源为 `checks.json`；本表由脚本同步生成，供人工审阅与自查使用。

## 状态口径

- `pass` 达标 / `fail` 未达标 / `unknown` 缺数据或需人工确认 / `na` 不适用 / `unable` 采集失败。
- `unknown` 与 `unable` 不进分母，不猜成 `pass`。
- 数据来源：`lab` 本地实验室、`probe` 静态/HTTP 探针、`field` CrUX 真实用户、`owner` 需站长确认。

## 规则总表

| 编号 | 域 | 规则 | 严重程度 | 绑定指标 | 数据来源 | 判定方式 |
|---|---|---|---|---|---|---|
| WPERF-METRIC-01 | A 核心指标门槛 | LCP 达标 | Critical | LCP | lab | metric_lhr |
| WPERF-METRIC-02 | A 核心指标门槛 | FCP 达标 | High | FCP | lab | metric_lhr |
| WPERF-METRIC-03 | A 核心指标门槛 | TBT 达标 | High | TBT | lab | metric_lhr |
| WPERF-METRIC-04 | A 核心指标门槛 | CLS 达标 | High | CLS | lab | metric_lhr |
| WPERF-METRIC-05 | A 核心指标门槛 | Speed Index 达标 | Medium | Speed Index | lab | metric_lhr |
| WPERF-METRIC-06 | A 核心指标门槛 | TTFB 达标 | High | TTFB | lab | metric_lhr |
| WPERF-METRIC-07 | A 核心指标门槛 | Lighthouse 性能分档 | Medium | Perf Score | lab | metric_lhr |
| WPERF-METRIC-08 | A 核心指标门槛 | INP 真实用户达标 | Critical | INP | field | metric_crux |
| WPERF-METRIC-09 | A 核心指标门槛 | LCP 真实用户达标 | Critical | LCP (field) | field | metric_crux |
| WPERF-METRIC-10 | A 核心指标门槛 | CLS 真实用户达标 | High | CLS (field) | field | metric_crux |
| WPERF-CRP-01 | B 关键渲染路径 | 渲染阻塞资源 | Critical | FCP / LCP | lab | lhr_render_blocking |
| WPERF-CRP-02 | B 关键渲染路径 | 未使用 CSS 规则 | Medium | FCP / 传输字节 | lab | lhr_audit |
| WPERF-CRP-03 | B 关键渲染路径 | 关键请求链过长 | High | LCP / FCP | lab | lhr_critical_chains |
| WPERF-CRP-04 | B 关键渲染路径 | 同步阻塞脚本 | Critical | FCP / TBT | probe | probe_blocking_scripts |
| WPERF-CRP-05 | B 关键渲染路径 | 脚本加载属性缺失 | Medium | TBT / 优先级 | probe | probe_script_defer |
| WPERF-CRP-06 | B 关键渲染路径 | HTML 文档体积过大 | Medium | TTFB / FCP | probe | probe_html_size |
| WPERF-CRP-07 | B 关键渲染路径 | DOM 规模过大 | Medium | 渲染 / 内存 | lab | lhr_dom_size |
| WPERF-CRP-08 | B 关键渲染路径 | 空的 href/src 属性 | Low | 请求数 / 优先级 | probe | probe_empty_src_href |
| WPERF-CRP-09 | B 关键渲染路径 | iframe / table 阻塞渲染 | Low | FCP / 布局 | probe | probe_iframe_table |
| WPERF-PRIO-01 | C 加载优先级与连接 | LCP 元素发现与优先级 | High | LCP | lab | lhr_lcp_discovery |
| WPERF-PRIO-02 | C 加载优先级与连接 | 关键源预连接 | Medium | LCP / TTFB | lab | lhr_preconnect |
| WPERF-PRIO-03 | C 加载优先级与连接 | 非首屏图片懒加载 | Medium | LCP / 传输字节 | lab | lhr_lazy_images |
| WPERF-PRIO-04 | C 加载优先级与连接 | 重定向链 | High | TTFB / LCP | lab | lhr_redirects |
| WPERF-PRIO-05 | C 加载优先级与连接 | HTTP/2 或 HTTP/3 | Medium | 多路复用 / TTFB | lab | lhr_modern_http |
| WPERF-PRIO-06 | C 加载优先级与连接 | LCP 资源预加载声明 | Medium | LCP | probe | probe_lcp_preload |
| WPERF-PRIO-08 | C 加载优先级与连接 | 入口重定向链（探针） | Medium | TTFB | probe | probe_redirect_chain |
| WPERF-PRIO-09 | C 加载优先级与连接 | 第三方域名分散 | Medium | 连接 / TBT | probe | probe_third_party_origins |
| WPERF-IMG-01 | D 图片与媒体 | 未声明尺寸的图片 | High | CLS | lab | lhr_unsized_images |
| WPERF-IMG-02 | D 图片与媒体 | 图片格式与交付优化 | High | LCP / 传输字节 | lab | lhr_image_delivery |
| WPERF-IMG-03 | D 图片与媒体 | 图片格式未现代化 | Medium | 传输字节 | probe | probe_image_format |
| WPERF-IMG-04 | D 图片与媒体 | 图片缺少宽高属性 | High | CLS | probe | probe_image_dimensions |
| WPERF-IMG-05 | D 图片与媒体 | 响应式图片缺失 | Medium | 传输字节 | probe | probe_responsive_images |
| WPERF-IMG-06 | D 图片与媒体 | 首屏大图体积过大 | High | LCP / 传输字节 | probe | probe_hero_image_size |
| WPERF-IMG-07 | D 图片与媒体 | favicon 优化 | Low | 请求 / 缓存 | probe | probe_favicon |
| WPERF-IMG-08 | D 图片与媒体 | 视口外图片懒加载声明 | Medium | 首屏带宽 | probe | probe_lazy_below_fold |
| WPERF-FONT-01 | E 字体 | font-display 策略 | High | FCP / CLS | lab | lhr_font_display |
| WPERF-FONT-02 | E 字体 | WOFF2 格式 | High | 字体字节 | probe | probe_font_woff2 |
| WPERF-FONT-03 | E 字体 | font-display 声明（探针） | High | FOIT / CLS | probe | probe_font_display |
| WPERF-FONT-04 | E 字体 | unicode-range 分片 | Medium | 字体字节 | probe | probe_font_unicode_range |
| WPERF-FONT-05 | E 字体 | 字体家族数量 | Medium | 字体字节 / 请求数 | probe | probe_font_count |
| WPERF-FONT-06 | E 字体 | 首屏字体预加载 | Medium | FCP / LCP | probe | probe_font_preload |
| WPERF-FONT-07 | E 字体 | 回退字体度量调整 | Medium | CLS | probe | probe_font_size_adjust |
| WPERF-FONT-08 | E 字体 | 第三方字体 CDN | Medium | TTFB / 连接 | probe | probe_third_party_font |
| WPERF-JS-01 | F 脚本与主线程 | 未使用的 JavaScript | High | TBT / 传输字节 | lab | lhr_unused_js |
| WPERF-JS-02 | F 脚本与主线程 | 主线程长任务 | High | TBT / INP | lab | lhr_long_tasks |
| WPERF-JS-03 | F 脚本与主线程 | 第三方脚本开销 | High | TBT / 请求数 | lab | lhr_third_parties |
| WPERF-JS-04 | F 脚本与主线程 | 重复 JavaScript 依赖 | Medium | 传输字节 / 解析 | lab | lhr_duplicated_js |
| WPERF-JS-05 | F 脚本与主线程 | 旧语法转译开销 | Medium | JS 解析 / 包体 | lab | lhr_legacy_js |
| WPERF-JS-06 | F 脚本与主线程 | 总传输字节过高 | Medium | 总字节 / LCP | lab | lhr_total_byte_weight |
| WPERF-JS-07 | F 脚本与主线程 | 同步第三方脚本（探针） | High | FCP / TBT | probe | probe_sync_third_party |
| WPERF-JS-08 | F 脚本与主线程 | 单脚本体积过大 | Medium | TBT / 解析 | probe | probe_bundle_size |
| WPERF-JS-09 | F 脚本与主线程 | 内联脚本长任务 | Medium | TBT / FCP | probe | probe_inline_long_task |
| WPERF-NET-01 | G 缓存与传输 | 缓存策略（Lighthouse） | Medium | 重复访问字节 | lab | lhr_cache |
| WPERF-NET-02 | G 缓存与传输 | 文本资源压缩 | High | 传输字节 / FCP | probe | probe_compression |
| WPERF-NET-03 | G 缓存与传输 | Cache-Control 策略 | Medium | 回访速度 | probe | probe_cache_control |
| WPERF-NET-04 | G 缓存与传输 | CDN 边缘分发 | Medium | TTFB | probe | probe_cdn |
| WPERF-NET-05 | G 缓存与传输 | 静态资源携带 Cookie | Medium | 请求头开销 / 缓存命中 | probe | probe_static_cookie |
| WPERF-NET-06 | G 缓存与传输 | Service Worker 离线/缓存 | Low | 回访 / 弱网 | probe | probe_service_worker |
| WPERF-CLS-01 | H 布局稳定性与渲染 | CLS 位移源 | High | CLS | lab | lhr_cls_culprits |
| WPERF-CLS-02 | H 布局稳定性与渲染 | 强制同步布局 | Medium | TBT / 渲染 | lab | lhr_forced_reflow |
| WPERF-CLS-03 | H 布局稳定性与渲染 | 非合成动画 | Medium | 帧率 / 主线程 | lab | lhr_non_composited_animations |
| WPERF-CLS-04 | H 布局稳定性与渲染 | 慢 CSS 选择器 | Low | 样式计算 | lab | lhr_audit |
| WPERF-CLS-05 | H 布局稳定性与渲染 | 移动端 viewport 声明 | Medium | 移动渲染 / 点击 | probe | probe_viewport |
| WPERF-CLS-06 | H 布局稳定性与渲染 | 动态内容预留尺寸 | Medium | CLS | probe | probe_layout_reserved |
| WPERF-RUM-01 | I 口径与真实用户 | CrUX 真实用户数据覆盖 | Medium | RUM p75 | owner | owner_crux |
| WPERF-RUM-02 | I 口径与真实用户 | 对照站与本机网络校验 | Medium | TTFB | owner | owner_baseline_control |
| WPERF-RUM-03 | I 口径与真实用户 | 自定义「打开到能用」指标 | Medium | 业务体感 | owner | owner_open_to_usable |
| WPERF-RUM-04 | I 口径与真实用户 | 回归棘轮与护栏 | Medium | 防回退 | owner | owner_ratchet |

## 修复处方索引

### WPERF-METRIC-01 · LCP 达标

- **根因**：视窗内最大内容元素（常为首屏大图或标题）到达太晚，通常源于关键渲染路径阻塞、LCP 资源发现晚或体积过大。
- **建议**：用 `<link rel="preload" as="image" fetchpriority="high">` 提前加载 LCP 元素；内联关键 CSS；把首屏大图压成 WebP/AVIF 并按显示尺寸输出；必要时上 SSR/SSG 直出首屏 HTML。
- **预期收益**：LCP 降低 0.6–1.5s（取决于当前 LCP 与媒体占比）
- **验证方式**：同口径冷缓存复测 ≥3 次，对比 p75 与 LCP 元素 URL
- **参考**：https://web.dev/articles/optimize-lcp

### WPERF-METRIC-02 · FCP 达标

- **根因**：浏览器首次绘制文字/图片之前被同步脚本或阻塞样式表卡住，或 TTFB 过高。
- **建议**：移除 `<head>` 中的同步脚本，加 `defer/async`；内联关键 CSS 并异步加载其余样式；缩短服务端响应时间。
- **预期收益**：FCP 降低 0.3–1.0s
- **验证方式**：复测 FCP 与 `render-blocking-insight` 预计节省
- **参考**：https://web.dev/articles/fcp

### WPERF-METRIC-03 · TBT 达标

- **根因**：加载阶段主线程被长任务（>50ms）占满，用户输入无法及时响应；实验室常用 TBT 作为 INP 的代理指标。
- **建议**：拆分长任务并插入 Yield Point（`scheduler.yield()` / `setTimeout(0)`）；非关键计算迁到 Web Worker；按需加载第三方脚本与低优先级模块。
- **预期收益**：TBT 降低 150–500ms；INP 预计改善 30–100ms（需真实用户验证）
- **验证方式**：复测 TBT、`long-tasks` 数量与总时长
- **参考**：https://web.dev/articles/tbt

### WPERF-METRIC-04 · CLS 达标

- **根因**：图片/广告/字体/动态 DOM 未预留尺寸，或异步注入内容导致已渲染元素位移。
- **建议**：给所有图片与嵌入内容设 `width`/`height` 或 `aspect-ratio`；字体用 `size-adjust` 对齐回退字形；广告位固定高度；动态插入内容放在视口外或使用占位容器。
- **预期收益**：CLS 降低 0.05–0.2
- **验证方式**：复测 CLS 与 `cls-culprits-insight` 位移源
- **参考**：https://web.dev/articles/cls

### WPERF-METRIC-05 · Speed Index 达标

- **根因**：首屏内容逐步可见的过程过长，常见于大图晚到、阻塞 CSS 或客户端渲染空白期。
- **建议**：优先保障首屏资源顺序（LCP > 关键 JS/CSS > 其余图片），用 SSR/静态外壳减少白屏，压缩与懒加载低优先级图片。
- **预期收益**：Speed Index 降低 0.5–2.0s
- **验证方式**：复测 Speed Index 与截图缩略图序列
- **参考**：https://web.dev/articles/speed-index

### WPERF-METRIC-06 · TTFB 达标

- **根因**：服务端处理慢、缺 CDN 边缘缓存、重定向链或测量机出口代理导致首字节延迟；先用量对照站排除本机网络因素。
- **建议**：接入 CDN 缓存 HTML/静态资源；加数据库查询缓存与服务端流式输出；消除多余重定向；用 CrUX TTFB 复核真实用户体感。
- **预期收益**：TTFB 降低 0.2–1.0s（若瓶颈在服务端）
- **验证方式**：对照站同测 + 复测 `server-response-time`；以 CrUX TTFB 为准
- **参考**：https://web.dev/articles/ttfb

### WPERF-METRIC-07 · Lighthouse 性能分档

- **根因**：分类得分低于良好档，说明多个指标或诊断项同时失分，需按问题表逐项归因。
- **建议**：以 LCP/TBT/CLS 三项为核心抓手，先处理 Blocker/Critical，再处理 High/Medium 机会项；不要为追分牺牲业务功能。
- **预期收益**：分数提升 10–30 分（视基线而定）
- **验证方式**：同配置复测 Lighthouse 性能分类分
- **参考**：https://developer.chrome.com/docs/lighthouse/performance/performance-scoring

### WPERF-METRIC-08 · INP 真实用户达标

- **根因**：INP 需要真实交互采集，实验室无法直接给出；真实用户交互延迟高通常来自长任务、事件回调过重或渲染更新过宽。
- **建议**：用 `web-vitals` 采集线上 INP p75 定位具体交互；拆分事件处理、用 `startTransition` 降低更新优先级、减少同步布局与重渲染。
- **预期收益**：INP p75 降低 50–150ms
- **验证方式**：接入 RUM 后按页面/交互维度看 p75 变化
- **参考**：https://web.dev/articles/inp

### WPERF-METRIC-09 · LCP 真实用户达标

- **根因**：真实网络与设备下的 LCP 与实验室模拟差异较大，常见原因是低端机、弱网、CDN 命中率或用户分布差异。
- **建议**：结合 CrUX 分布与 RUM 分设备/网络拆解，优先优化 p75 用户占比最高的页面与资源；对照实验室结果定位环境差异。
- **预期收益**：LCP p75 降低 0.4–1.2s
- **验证方式**：CrUX 28 天滚动窗口或 RUM 同口径对比
- **参考**：https://developer.chrome.com/docs/crux

### WPERF-METRIC-10 · CLS 真实用户达标

- **根因**：真实用户滚动、路由切换或异步广告导致的位移在实验室单次加载中未必复现。
- **建议**：对动态插入区域预留空间，监控 `layout-shift` 条目定位真实触发元素；避免无尺寸第三方嵌入。
- **预期收益**：CLS p75 降低 0.03–0.15
- **验证方式**：CrUX / RUM 按页面维度复测
- **参考**：https://web.dev/articles/cls

### WPERF-CRP-01 · 渲染阻塞资源

- **根因**：`<head>` 内的同步 CSS/JS 阻塞首次绘制，浏览器必须等其下载解析完才能渲染页面。
- **建议**：非关键 CSS 用 `media="print" onload="this.media='all'"` 或内联关键 CSS 后异步加载；脚本加 `defer`/`async`，首屏不需要的脚本延后到交互后加载。
- **预期收益**：FCP 降低 0.3–1.2s
- **验证方式**：复测 `render-blocking-insight` 预计节省与 FCP
- **参考**：https://web.dev/articles/render-blocking-resources

### WPERF-CRP-02 · 未使用 CSS 规则

- **根因**：样式表包含大量当前页未使用的规则，增加下载、解析与 CSSOM 构建成本。
- **建议**：按路由拆分 CSS、移除死规则；用构建工具的 CSS_tree-shaking 与关键 CSS 提取；避免全站大样式表首屏加载。
- **预期收益**：CSS 传输减少 20–60%，FCP 降低 0.1–0.4s
- **验证方式**：复测 `unused-css-rules` 浪费字节与 CSS 总字节
- **参考**：https://web.dev/articles/remove-unused-css

### WPERF-CRP-03 · 关键请求链过长

- **根因**：资源串行依赖（如 JS 动态注入 CSS 再加载图片）形成多层往返，网络 RTT 被逐级放大。
- **建议**：把首屏资源声明在 HTML 中，用 `preload`/`preconnect` 缩短发现链；避免由 JS 串行注入首屏关键样式与图片。
- **预期收益**：关键路径减少 1–3 个 RTT，LCP 降低 0.2–0.8s
- **验证方式**：复测 `network-dependency-tree-insight` 与瀑布图
- **参考**：https://web.dev/articles/critical-rendering-path

### WPERF-CRP-04 · 同步阻塞脚本

- **根因**：HTML 中的 `<script>` 没有 `defer`/`async`/`type="module"`，解析 HTML 时必须停下来下载并执行。
- **建议**：给外部脚本加 `defer`（有依赖顺序）或 `async`（无依赖）；非首屏脚本改为动态插入或 `requestIdleCallback` 加载。
- **预期收益**：FCP 降低 0.2–1.0s
- **验证方式**：复测 DOMContentLoaded 与阻塞脚本数量
- **参考**：https://web.dev/articles/effects-of-javascript-on-fcp

### WPERF-CRP-05 · 脚本加载属性缺失

- **根因**：外部脚本未声明加载策略，浏览器按默认高优先级同步处理，可能抢占 LCP 图片带宽。
- **建议**：首屏必需脚本用 `defer`；分析/埋点/社交类脚本用 `async` + 延迟加载，必要时对 LCP 图片加 `fetchpriority="high"`。
- **预期收益**：TBT 降低 50–200ms
- **验证方式**：复测脚本标签属性与资源优先级
- **参考**：https://web.dev/articles/script-loading

### WPERF-CRP-06 · HTML 文档体积过大

- **根因**：HTML 内联过多数据、DOM 过大或模板冗余，增加传输与解析时间；理想首屏 HTML 可控制在约 15KB 内（压缩后更小）。
- **建议**：把内联 JSON 数据改为按需接口或外部缓存文件；压缩 HTML；避免整表/全量列表直出；启用 Brotli/Gzip。
- **预期收益**：HTML 传输减少 30–70%，FCP 降低 0.1–0.4s
- **验证方式**：复测文档 `transferSize` 与 `document-latency-insight`
- **参考**：https://web.dev/articles/optimize-lcp

### WPERF-CRP-07 · DOM 规模过大

- **根因**：DOM 节点过多或嵌套过深，拉长样式计算、布局与重绘，并增加内存压力。
- **建议**：长列表虚拟化（只渲染视口附近节点）；减少无意义包装层；拆分首屏与视口外内容按需渲染。
- **预期收益**：布局耗时降低 20–50%，滚动更稳定
- **验证方式**：复测 `dom-size-insight` 节点数与深度
- **参考**：https://web.dev/articles/dom-size-and-interactive

### WPERF-CRP-08 · 空的 href/src 属性

- **根因**：`<img src="">`、`<script src="">` 或空 `href` 可能触发对当前页的额外请求或意外导航。
- **建议**：移除空属性；图片加载前用占位背景或占位图，不要写空 `src`。
- **预期收益**：减少 1–数个无效请求
- **验证方式**：复查 HTML 中是否仍存在空 `src`/`href`
- **参考**：https://html.spec.whatwg.org/

### WPERF-CRP-09 · iframe / table 阻塞渲染

- **根因**：iframe 内资源会阻塞父页部分资源下载与解析；table 需生成完整渲染树后一次性绘制，大表格成本高。
- **建议**：iframe 加 `loading="lazy"` 并延迟到交互后插入；大表格改用列表/虚拟滚动或分块渲染。
- **预期收益**：首屏请求数减少，布局耗时下降
- **验证方式**：复测 iframe 加载时机与长任务
- **参考**：https://web.dev/articles/iframe

### WPERF-PRIO-01 · LCP 元素发现与优先级

- **根因**：LCP 图片被发现太晚（由 CSS background-image 或 JS 注入）、被 lazy 加载或优先级被其他资源抢占。
- **建议**：优先用原生 `<img>` 承载 LCP 元素（优先级高于 CSS 背景图）；必要时加 `<link rel="preload" as="image" fetchpriority="high">`；确保 LCP 图片没有 `loading="lazy"`。
- **预期收益**：LCP 降低 0.3–1.0s
- **验证方式**：复测 `lcp-discovery-insight` 与 LCP 元素请求起始时间
- **参考**：https://web.dev/articles/optimize-lcp

### WPERF-PRIO-02 · 关键源预连接

- **根因**：关键第三方源（CDN、字体、API）未提前建立 DNS/TCP/TLS 连接，首屏请求多花 1–3 个 RTT。
- **建议**：对 1–3 个最关键的跨域源加 `<link rel="preconnect">`；不确定是否首屏必需时用 `dns-prefetch`；不要对过多域名预连接。
- **预期收益**：关键资源节省 100–400ms
- **验证方式**：复测 `uses-rel-preconnect`/`lcp-discovery-insight`
- **参考**：https://web.dev/articles/preconnect-and-dns-prefetch

### WPERF-PRIO-03 · 非首屏图片懒加载

- **根因**：视口外图片在首屏一并下载，抢占 LCP 与关键 JS 带宽。
- **建议**：非首屏图片加 `loading="lazy"`（仅对非 LCP 元素）；已确定在首屏的图片不要懒加载。
- **预期收益**：首屏图片字节减少 30–80%，LCP 降低 0.1–0.5s
- **验证方式**：复测 `offscreen-images`/`image-delivery-insight` 与首屏请求数
- **参考**：https://web.dev/articles/lazy-loading-images

### WPERF-PRIO-04 · 重定向链

- **根因**：HTTP→HTTPS、apex→www、多跳跳转增加整轮 RTT，且可能丢失资源提示与缓存。
- **建议**：服务端配置 301 永久跳转，把入口统一到最终 URL（含 HTTPS 与 www/apex）；站内链接直接写最终地址；消除多跳。
- **预期收益**：每减少一跳节省 1 个 RTT（约 100–500ms）
- **验证方式**：复测 `redirects` 与 `document-latency-insight`
- **参考**：https://web.dev/articles/redirects

### WPERF-PRIO-05 · HTTP/2 或 HTTP/3

- **根因**：仍使用 HTTP/1.1，缺少多路复用与头部压缩，多资源并发受限。
- **建议**：在 CDN/服务端启用 HTTP/2 与 HTTP/3（QUIC）；启用后无需再做域名分片，适度收敛域名以减少 DNS/TLS 开销。
- **预期收益**：多资源加载节省 0.2–0.8s（弱网更明显）
- **验证方式**：复测 `modern-http-insight` 与协议列
- **参考**：https://web.dev/articles/http2

### WPERF-PRIO-06 · LCP 资源预加载声明

- **根因**：首屏主图或关键字体既无 preload 也无高优先级提示，需等 HTML/CSS 解析后才发起请求。
- **建议**：对明确的首屏主图加 `<link rel="preload" as="image" fetchpriority="high">`；对首屏关键字体加 `<link rel="preload" as="font" crossorigin>`。
- **预期收益**：LCP 降低 0.2–0.6s
- **验证方式**：复测 LCP 资源 `startTime` 是否提前
- **参考**：https://web.dev/articles/preload-critical-assets

### WPERF-PRIO-08 · 入口重定向链（探针）

- **根因**：入口 URL 存在一跳以上跳转或明文 HTTP 入口，首字节前浪费 RTT。
- **建议**：直接访问最终 HTTPS URL；在服务端做单跳 301；更新站点内所有入口链接与站点地图。
- **预期收益**：每跳节省 100–500ms
- **验证方式**：复测探针 `redirect_chain` 长度
- **参考**：https://developer.chrome.com/docs/lighthouse/performance/redirects

### WPERF-PRIO-09 · 第三方域名分散

- **根因**：静态资源与第三方脚本分散在过多域名，带来额外 DNS/TCP/TLS 与隐私隔离开销。
- **建议**：自托管可自托管的库与字体到同源；合并或下线无用第三方；保留必要的 CDN 与隔离域名，适度收敛而非盲目合并。
- **预期收益**：连接建立减少 0.1–0.5s
- **验证方式**：复查首屏请求域名数与 `third-parties-insight`
- **参考**：https://web.dev/articles/third-party-summary

### WPERF-IMG-01 · 未声明尺寸的图片

- **根因**：图片缺少 `width`/`height` 或 `aspect-ratio`，加载完成前不占位，造成布局偏移。
- **建议**：为所有 `<img>` 显式写 `width`/`height`（与显示比例一致）或用 CSS `aspect-ratio`；避免用固定宽高但加载失败时变形的骨架。
- **预期收益**：CLS 降低 0.02–0.15
- **验证方式**：复测 `unsized-images` 与 `cls-culprits-insight`
- **参考**：https://web.dev/articles/unsized-images

### WPERF-IMG-02 · 图片格式与交付优化

- **根因**：大图仍用 PNG/JPEG 未转 WebP/AVIF，或按远超显示尺寸的分辨率输出、未做压缩。
- **建议**：用 AVIF/WebP 并保留合理质量；按 `srcset`/`sizes` 提供多尺寸；构建期预生成，不依赖运行时在线转换（避免第三方免费额度耗尽）。
- **预期收益**：图片字节减少 30–70%，LCP 降低 0.2–1.0s
- **验证方式**：复测 `image-delivery-insight` 与图片请求字节
- **参考**：https://web.dev/articles/uses-webp-images

### WPERF-IMG-03 · 图片格式未现代化

- **根因**：HTML 中引用的图片为 PNG/JPEG/GIF 且未配 `<picture>` 现代格式回退。
- **建议**：改用 `<picture><source type="image/avif"><source type="image/webp"><img ...></picture>`；动画 GIF 改 WebM/APNG 或合理压缩策略。
- **预期收益**：图片字节减少 20–60%
- **验证方式**：复查 HTML 图片扩展名与 `picture/source`
- **参考**：https://web.dev/articles/serve-images-webp

### WPERF-IMG-04 · 图片缺少宽高属性

- **根因**：静态 HTML 中的 `<img>` 未设置 `width`/`height`，浏览器无法预留空间。
- **建议**：给每个 `<img>` 补 `width`/`height` 或 CSS `aspect-ratio`；响应式图片保持宽高比一致。
- **预期收益**：CLS 降低 0.02–0.15
- **验证方式**：复查 HTML 图片属性与 CLS
- **参考**：https://web.dev/articles/cls

### WPERF-IMG-05 · 响应式图片缺失

- **根因**：大图直接用单一 URL 服务所有屏幕宽度，移动端下载了桌面尺寸原图。
- **建议**：提供 `srcset` + `sizes` 或 `<picture>` 按断点输出；服务端/构建期生成多尺寸变体。
- **预期收益**：移动端图片字节减少 40–80%
- **验证方式**：在移动仿真下复测图片 `transferSize`
- **参考**：https://web.dev/articles/responsive-images

### WPERF-IMG-06 · 首屏大图体积过大

- **根因**：首屏主图传输字节偏高，在 Slow 4G 下需要多个 RTT 才能完成下载。
- **建议**：按实际显示尺寸重编码为 WebP/AVIF，目标首屏主图尽量 <100–150KB；优先保障 LCP 图片带宽，压缩并延后其余图片。
- **预期收益**：LCP 降低 0.3–1.0s
- **验证方式**：复测首屏主图 `transferSize` 与 LCP
- **参考**：https://web.dev/articles/optimize-lcp

### WPERF-IMG-07 · favicon 优化

- **根因**：缺少 favicon 声明或 favicon 体积过大、缓存过短，产生额外 404 或重复请求。
- **建议**：提供体积小的 ICO/SVG favicon 并设置长缓存 `Cache-Control`。
- **预期收益**：减少 404 与重复请求
- **验证方式**：复查 favicon 请求状态与缓存头
- **参考**：https://web.dev/articles/favicon

### WPERF-IMG-08 · 视口外图片懒加载声明

- **根因**：首屏以下的图片未声明 `loading="lazy"`，与 LCP 资源争抢带宽。
- **建议**：对视口外图片统一加 `loading="lazy"`；注意不要给 LCP 元素加 lazy。
- **预期收益**：首屏图片请求减少 30–70%
- **验证方式**：复测首屏图片请求数与 LCP
- **参考**：https://web.dev/articles/lazy-loading-images

### WPERF-FONT-01 · font-display 策略

- **根因**：自定义字体未设置 `font-display`，可能触发 FOIT（文字不可见）或导致回退字体切换产生 CLS。
- **建议**：为 `@font-face` 添加 `font-display: swap`（或 `optional` 用于非关键字体），并用 `size-adjust` 让回退字体度量接近目标字体。
- **预期收益**：FCP 降低 0.1–0.5s，CLS 降低 0.01–0.05
- **验证方式**：复测 `font-display-insight` 与文本渲染时机
- **参考**：https://web.dev/articles/font-best-practices

### WPERF-FONT-02 · WOFF2 格式

- **根因**：自托管字体仍使用 TTF/OTF/WOFF 而非 WOFF2，体积通常大 30–50%。
- **建议**：将自托管字体转换为 WOFF2；保留必要字符集，用 `unicode-range` 分片加载。
- **预期收益**：字体字节减少 30–50%
- **验证方式**：复查 `@font-face` 的 `src` 格式与字体请求字节
- **参考**：https://web.dev/articles/font-best-practices

### WPERF-FONT-03 · font-display 声明（探针）

- **根因**：CSS `@font-face` 中未声明 `font-display`，浏览器默认可能阻塞文本绘制。
- **建议**：在 `@font-face` 中加 `font-display: swap` / `optional`；首屏关键字体可配合 preload 缩短切换窗口。
- **预期收益**：文本可见时间提前 0.1–0.5s
- **验证方式**：复查 CSS `@font-face` 声明
- **参考**：https://web.dev/articles/font-display

### WPERF-FONT-04 · unicode-range 分片

- **根因**：整份字体包含大量页面用不到的字符（尤其 CJK 字体），一次性下载浪费带宽。
- **建议**：按语言/字符子集拆分并用 `unicode-range` 声明；中文站点优先考虑系统字体或子集化，避免整包中文字体。
- **预期收益**：字体字节减少 40–90%（CJK 场景收益最大）
- **验证方式**：复查字体子集数量与实际下载字节
- **参考**：https://web.dev/articles/reduce-webfont-size

### WPERF-FONT-05 · 字体家族数量

- **根因**：加载超过两种字体家族（或过多字重），放大下载与 FOIT/FOUT 风险。
- **建议**：收敛到 ≤2 个字体家族，优先使用系统安全字体；非关键字重用字体变体或合成策略替代。
- **预期收益**：字体请求减少 1–数个，字节减少 30–60%
- **验证方式**：复查 `@font-face` 家族/字重数量与字体请求
- **参考**：https://web.dev/articles/font-best-practices

### WPERF-FONT-06 · 首屏字体预加载

- **根因**：首屏文字使用的自定义字体只在 CSS 中被发现，请求启动晚于关键 CSS 解析。
- **建议**：对首屏必需字体加 `<link rel="preload" as="font" type="font/woff2" crossorigin>`；只预加载真正首屏用到的 1–2 个字重。
- **预期收益**：字体到达提前 100–400ms
- **验证方式**：复查 preload 声明与字体请求起始时间
- **参考**：https://web.dev/articles/preload-webfonts

### WPERF-FONT-07 · 回退字体度量调整

- **根因**：自定义字体与系统回退字体度量差异大，字体加载完成后文本行宽/行数变化造成 CLS。
- **建议**：用 `size-adjust`、`ascent-override`、`descent-override` 定义 `@font-face` 回退字体，使度量贴近目标字体。
- **预期收益**：字体相关 CLS 降低 0.01–0.08
- **验证方式**：复测 `cls-culprits-insight` 中字体位移项
- **参考**：https://web.dev/articles/css-size-adjust

### WPERF-FONT-08 · 第三方字体 CDN

- **根因**：字体来自 Google Fonts 等第三方 CDN，增加跨域连接与不可控的下载延迟（部分网络下还可能不稳定）。
- **建议**：自托管 WOFF2 字体并配 `font-display` 与长缓存；如必须用 CDN，加 `preconnect` 到 `fonts.gstatic.com` 并限制家族/字重。
- **预期收益**：字体请求节省 100–500ms
- **验证方式**：复查字体请求域名与连接耗时
- **参考**：https://web.dev/articles/font-best-practices

### WPERF-JS-01 · 未使用的 JavaScript

- **根因**：下载的 JS 中相当比例在当前页未执行，浪费解析编译时间与带宽。
- **建议**：按路由做代码分割（dynamic import）、Tree-shaking 去除死代码；移除未使用的第三方库与 polyfill。
- **预期收益**：JS 传输减少 20–60%，TBT 降低 100–400ms
- **验证方式**：复测 `unused-javascript` 与 JS 总字节
- **参考**：https://web.dev/articles/remove-unused-code

### WPERF-JS-02 · 主线程长任务

- **根因**：存在 >50ms 的长任务，阻塞输入响应与渲染；直接拉高 TBT 并影响真实用户 INP。
- **建议**：把长任务拆成 <50ms 的小块并让出主线程（`scheduler.yield()` / `setTimeout(0)`）；计算密集逻辑迁到 Web Worker；延后初始化非首屏模块。
- **预期收益**：TBT 降低 150–500ms，INP 预计改善 30–100ms
- **验证方式**：复测 `long-tasks` 数量、最长时长与 TBT
- **参考**：https://web.dev/articles/long-tasks

### WPERF-JS-03 · 第三方脚本开销

- **根因**：统计、广告、客服等第三方脚本同步阻塞或占用大量主线程，且不受本方代码直接控制。
- **建议**：延迟到首屏可用后加载；用 `async`/`defer` 或 iframe/sandbox 隔离；下线无用第三方；对黑盒脚本标记「需验证」并做 A/B 观察。
- **预期收益**：TBT 降低 100–400ms，请求数减少 1–5 个
- **验证方式**：复测 `third-parties-insight` 与各脚本阻塞时间
- **参考**：https://web.dev/articles/third-party-summary

### WPERF-JS-04 · 重复 JavaScript 依赖

- **根因**：多个 bundle 打包了相同库的不同版本或重复模块，增加下载与执行成本。
- **建议**：用构建工具去重依赖（如 resolve.alias、pnpm 严格锁版本），拆分共享 chunk 并固定公共依赖版本。
- **预期收益**：JS 字节减少 5–25%
- **验证方式**：复测 `duplicated-javascript-insight`
- **参考**：https://web.dev/articles/duplicated-javascript

### WPERF-JS-05 · 旧语法转译开销

- **根因**：为老旧浏览器过度转译与注入 polyfill，产生冗余代码与额外解析成本。
- **建议**：按实际浏览器支持矩阵设置 `browserslist`，采用差异化 serving（modern/legacy 双包），移除不必要的 core-js polyfill。
- **预期收益**：JS 体积减少 10–30%，解析耗时下降
- **验证方式**：复测 `legacy-javascript-insight`
- **参考**：https://web.dev/articles/serve-modern-code-to-modern-browsers

### WPERF-JS-06 · 总传输字节过高

- **根因**：首屏总体积偏大，在限速网络下拖慢完整加载与关键资源竞争。
- **建议**：按资源类型排字节榜（JS/CSS/图片/字体），优先压缩占比最高项；非首屏资源延迟加载；启用 Brotli。
- **预期收益**：总字节减少 20–50%
- **验证方式**：复测 `total-byte-weight` 与 `resource-summary`
- **参考**：https://web.dev/articles/total-byte-weight

### WPERF-JS-07 · 同步第三方脚本（探针）

- **根因**：HTML 中直接引入未加 `async`/`defer` 的第三方脚本，阻塞 HTML 解析且受外部服务波动影响。
- **建议**：改为 `async`/`defer` 或延后到 `load`/交互后注入；关键路径禁止放第三方统计与广告；标记黑盒脚本需验证。
- **预期收益**：FCP 降低 0.2–0.9s
- **验证方式**：复测阻塞脚本数与 FCP
- **参考**：https://web.dev/articles/effects-of-javascript-on-fcp

### WPERF-JS-08 · 单脚本体积过大

- **根因**：单个 JS 文件体积过大，解析编译集中且难以按需加载。
- **建议**：按路由/功能拆包（dynamic import）；剔除大依赖或替换为轻量实现；开启压缩与 Tree-shaking，检查 sourcemap 是否误上线。
- **预期收益**：单包体积减少 30–70%，TBT 降低 50–250ms
- **验证方式**：复测单脚本 `transferSize` 与 `bootup-time`
- **参考**：https://web.dev/articles/code-splitting

### WPERF-JS-09 · 内联脚本长任务

- **根因**：HTML 中的内联脚本执行重计算或大循环，直接阻塞解析与首次绘制。
- **建议**：将重逻辑移出关键路径，拆分为异步任务或 Web Worker；首屏只保留必要的小段初始化代码。
- **预期收益**：FCP 降低 0.1–0.5s，TBT 降低 50–200ms
- **验证方式**：复测 `long-tasks` 中对应内联脚本的耗时
- **参考**：https://web.dev/articles/long-tasks

### WPERF-NET-01 · 缓存策略（Lighthouse）

- **根因**：静态资源缓存时间过短或缺失，导致回访重复下载。
- **建议**：带内容哈希的静态资源设 `Cache-Control: public, max-age=31536000, immutable`；HTML 设短缓存或 `no-cache` 配合 ETag 协商。
- **预期收益**：回访传输字节减少 50–90%
- **验证方式**：复测 `cache-insight` 与响应头
- **参考**：https://web.dev/articles/http-cache

### WPERF-NET-02 · 文本资源压缩

- **根因**：HTML/CSS/JS 未启用 Brotli 或 Gzip，文本资源体积比压缩后大 3–5 倍。
- **建议**：在 CDN/Nginx 启用 Brotli（回退 Gzip）；确保 `Content-Encoding` 正确且不要把已压缩图片再压缩。
- **预期收益**：文本资源减少 60–80%，FCP 降低 0.2–0.6s
- **验证方式**：复测 `document-latency-insight` 与资源 `Content-Encoding`
- **参考**：https://web.dev/articles/optimize-text-compression

### WPERF-NET-03 · Cache-Control 策略

- **根因**：静态资源缺少 `Cache-Control` 或 `max-age` 过短，浏览器反复发起请求。
- **建议**：静态资源用长缓存 + immutable；HTML/API 用 `no-cache` + ETag；避免对静态资源使用 `no-store`。
- **预期收益**：回访请求数减少 30–70%
- **验证方式**：复查抽样静态资源响应头
- **参考**：https://web.dev/articles/http-cache

### WPERF-NET-04 · CDN 边缘分发

- **根因**：静态资源或 HTML 未走 CDN 边缘节点，跨地域用户 TTFB 偏高。
- **建议**：静态资源全站接入 CDN；内容型站点可考虑 HTML 边缘缓存/SSR 边缘渲染；用 CrUX 分地域 TTFB 验证收益。
- **预期收益**：跨地域 TTFB 降低 0.2–1.0s
- **验证方式**：复查响应头 CDN 标识与 CrUX TTFB
- **参考**：https://web.dev/articles/ttfb

### WPERF-NET-05 · 静态资源携带 Cookie

- **根因**：静态资源与页面同域且响应带 `Set-Cookie` 或请求携带大 Cookie，增加请求头开销并影响 CDN 缓存命中。
- **建议**：把静态资源放到无 Cookie 的独立域名（与 CDN 配合），或对静态路径禁止下发 Cookie；控制 Cookie 大小。
- **预期收益**：请求头减少 0.2–2KB/请求，CDN 命中率提升
- **验证方式**：复查静态资源请求/响应 Cookie 头
- **参考**：https://web.dev/articles/http-cache

### WPERF-NET-06 · Service Worker 离线/缓存

- **根因**：未注册 Service Worker，弱网与回访场景缺少资源缓存与离线兜底（内容型站点可按需评估）。
- **建议**：对高频回访或工具类应用注册 SW 做静态资源预缓存与网络优先策略；内容站先评估缓存失效与更新复杂度，不盲目引入。
- **预期收益**：回访加载减少 0.2–1.0s；离线可用
- **验证方式**：复查 `navigator.serviceWorker` 注册与缓存命中
- **参考**：https://web.dev/articles/service-worker-lifecycle

### WPERF-CLS-01 · CLS 位移源

- **根因**：页面加载期间存在具体元素发生位移（图片、广告、字体、动态插入内容）。
- **建议**：按 `cls-culprits-insight` 列出的元素逐一预留尺寸或固定容器高度；避免在已有内容上方插入新节点。
- **预期收益**：CLS 降低 0.03–0.15
- **验证方式**：复测 CLS 与位移源列表
- **参考**：https://web.dev/articles/cls

### WPERF-CLS-02 · 强制同步布局

- **根因**：JS 交替读布局属性与写样式（如读 `offsetHeight` 后改 DOM），触发强制同步布局和布局抖动。
- **建议**：批量读后批量写；用 `requestAnimationFrame` 分离读写；缓存几何信息，避免在循环中触发样式重算。
- **预期收益**：主线程布局耗时降低 20–60%
- **验证方式**：复测 `forced-reflow-insight` 与长任务
- **参考**：https://web.dev/articles/avoid-large-complex-layouts-and-layout-thrashing

### WPERF-CLS-03 · 非合成动画

- **根因**：动画修改 `top`/`left`/`width` 等触发布局与重绘的属性，容易掉帧。
- **建议**：改用 `transform` 与 `opacity` 实现动画，必要时用 `will-change` 提示合成层；避免滥用滤镜与 box-shadow 动画。
- **预期收益**：动画帧率提升，主线程占用下降
- **验证方式**：复测 `non-composited-animations` 与录制帧率
- **参考**：https://web.dev/articles/animations-guide

### WPERF-CLS-04 · 慢 CSS 选择器

- **根因**：选择器层级过深或含昂贵通配/属性匹配，增加样式计算耗时（CSS 选择器从右向左匹配）。
- **建议**：降低嵌套深度，优先类选择器与 BEM，避免宽泛后代选择器与 CSS 表达式。
- **预期收益**：样式计算降低 5–20%
- **验证方式**：复测 `slow-css-selector-insight`
- **参考**：https://web.dev/articles/reduce-the-scope-and-complexity-of-style-calculations

### WPERF-CLS-05 · 移动端 viewport 声明

- **根因**：缺少 `<meta name="viewport" content="width=device-width, initial-scale=1">`，移动端被按桌面宽度缩放渲染。
- **建议**：在 `<head>` 中添加 viewport 声明；避免 `user-scalable=no` 等损害可访问性的设置。
- **预期收益**：移动端布局与点击体验恢复正常
- **验证方式**：复测 `viewport-insight` 与移动端截图
- **参考**：https://web.dev/articles/viewport

### WPERF-CLS-06 · 动态内容预留尺寸

- **根因**：广告、嵌入卡片、异步列表等容器未设置最小高度或占位，内容到达后挤动页面。
- **建议**：给异步容器设 `min-height` 或固定 `aspect-ratio` 占位；使用骨架屏时保持与真实内容一致的尺寸（骨架屏不算「能用」）。
- **预期收益**：CLS 降低 0.02–0.1
- **验证方式**：复测 CLS 与滚动过程布局位移
- **参考**：https://web.dev/articles/cls

### WPERF-RUM-01 · CrUX 真实用户数据覆盖

- **根因**：本次仅提供本地实验室数据，或站点流量不足导致 CrUX 无数据；实验室分数不能代表真实用户体感。
- **建议**：提供 Google API Key 以接入 CrUX p75，或在站点部署 `web-vitals` 采集自有 RUM；无数据时如实标注，不臆造。
- **预期收益**：结论置信度提升（不改变页面本身性能）
- **验证方式**：运行 `probe.py --crux` 或查看 RUM 面板 p75
- **参考**：https://developer.chrome.com/docs/crux

### WPERF-RUM-02 · 对照站与本机网络校验

- **根因**：测量机若走代理、跨境或公司网关，会让所有站点 TTFB 一起变慢，导致误判目标站服务端问题。
- **建议**：同时间量一个公认很快的对照站；两者 TTFB 接近则说明是测量链路问题，真实用户 TTFB 以 CrUX 为准。
- **预期收益**：避免误判与无效优化
- **验证方式**：对照站与目标站同口径 TTFB 对比
- **参考**：https://web.dev/articles/ttfb

### WPERF-RUM-03 · 自定义「打开到能用」指标

- **根因**：LCP 只衡量内容绘制，不等于用户真的能输入/点击/完成核心操作；骨架屏会掩盖真实可用时间。
- **建议**：为核心操作定义可执行的完成判定（如主按钮可点、输入框可输入），冷缓存限速下每组 ≥10 次取 p75，并与 LCP 一起看。
- **预期收益**：对齐技术数字与用户体感
- **验证方式**：复测自定义 ready 判定的 p50/p75/p95
- **参考**：https://web.dev/articles/vitals

### WPERF-RUM-04 · 回归棘轮与护栏

- **根因**：单次优化后没有留基线与回归门禁，后续改动容易悄悄把性能吃回去。
- **建议**：把本次 p75 记为上限，CI 中跑同口径体检与 `compare.py`；核心指标回退即告警，视觉/功能/SEO 字段设护栏。
- **预期收益**：长期保持优化收益
- **验证方式**：每次发布前跑同口径 diff 与棘轮检查
- **参考**：https://developer.chrome.com/docs/crux
