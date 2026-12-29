# 指标与术语表

| 术语 | 含义 | 阈值口径（良好 / 需改进 / 差） | 数据来源 |
|---|---|---|---|
| LCP | Largest Contentful Paint，视窗内最大内容元素绘制时间；用户第一次交互后停止记录 | ≤2.5s / 2.5–4.0s / >4.0s | 实验室 + CrUX |
| INP | Interaction to Next Paint，交互到下一次绘制的延迟，取页面生命周期较差交互 | ≤200ms / 200–500ms / >500ms | 仅真实用户（CrUX/RUM） |
| CLS | Cumulative Layout Shift，累计布局偏移分数 | ≤0.1 / 0.1–0.25 / >0.25 | 实验室 + CrUX |
| FCP | First Contentful Paint，首次绘制文本/图片/非空白 Canvas 或 SVG | ≤1.8s / 1.8–3.0s / >3.0s | 实验室 + CrUX |
| TTFB | Time to First Byte，首字节时间（CrUX 口径含重定向） | ≤0.8s / 0.8–1.8s / >1.8s | 实验室 + CrUX |
| TBT | Total Blocking Time，加载阶段主线程长任务超过 50ms 部分的总和 | ≤200ms / 200–600ms / >600ms | 仅实验室，INP 代理指标 |
| Speed Index | 首屏内容可见过程的平均时间 | ≤3.4s / 3.4–5.8s / >5.8s | 仅实验室 |
| TT I | Time to Interactive，页面可稳定响应输入的时间（Lighthouse 13 仍保留） | 参考项 | 仅实验室 |
| CrUX | Chrome User Experience Report，Google 收集的匿名真实用户性能数据，按 p75 统计 | 真实用户权威口径之一 | 云端 API |
| RUM | Real User Monitoring，站点自建真实用户性能埋点（常用 `web-vitals`） | 按自有口径 p75 | 站点自有 |
| 实验室数据 | 固定设备与网络模拟下在受控环境测得，可复现但不等于真实体感 | 用于定位与复检 | 本地 Lighthouse |
| 冷缓存 | 每次测量使用全新浏览器上下文、无缓存，模拟首次访问 | 默认口径 | 采集脚本 |
| p50 / p75 / p95 | 50% / 75% / 95% 分位；性能结论惯例看 p75 | 不报单次均值 | 多轮采样 |
| 关键渲染路径 | 浏览器把 HTML/CSS/JS 转为屏幕像素所经过的步骤序列（DOM、CSSOM、渲染树、布局、绘制） | 优化首屏的主战场 | 原理 |
| 渲染阻塞资源 | 阻塞首次绘制的同步 `<script>` 与阻塞样式表 | 见 WPERF-CRP-01 | Lighthouse |
| Lantern 模拟 | Lighthouse 基于 trace 对网络与 CPU 做模拟，给出估算指标与节省时间 | 估算值，非真实设备实测 | Lighthouse |
| Lighthouse Insight | Lighthouse 13 引入的诊断项（如 `lcp-discovery-insight`），替代部分旧版 opportunity | 证据来源之一 | LHR |
| 棘轮 / 护栏 | 记录当前 p75 作上限只许变好；黄金测试、视觉回归、功能冒烟、SEO 字段一致作护栏 | 防回退机制 | 复检流程 |
| 对照站 | 同时间用同链路测一个公认很快的站点，用于识别测量机自身网络问题 | 诊断 TTFB 前必做 | 测量纪律 |
| 打开到能用 | 自定义业务指标：起点为导航开始，终点为核心操作真的可执行（骨架屏不算） | 由用户定义 | 业务体感 |
