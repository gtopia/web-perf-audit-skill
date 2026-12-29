<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
:root{--bg:#f7f8fa;--card:#fff;--fg:#1c2330;--muted:#5c6675;--line:#e4e8ef;--accent:#2563eb;--bad:#c2410c;--ok:#15803d;--warn:#a16207}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.7 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:32px 20px 64px}
header{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 26px;margin-bottom:20px}
header h1{font-size:22px;margin:0 0 6px;font-weight:600}
header .meta{color:var(--muted);font-size:13px}
main{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:26px 30px}
h1,h2,h3,h4{line-height:1.35;font-weight:600}
h2{font-size:19px;margin:34px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}
h3{font-size:16px;margin:24px 0 10px}
h4{font-size:15px;margin:18px 0 8px}
p{margin:10px 0}
ul{padding-left:20px;margin:10px 0}
li{margin:5px 0}
code{font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;background:#f1f4f8;padding:1px 5px;border-radius:4px;word-break:break-all}
pre{background:#111827;color:#e5e7eb;padding:14px 16px;border-radius:8px;overflow:auto;font:13px/1.6 ui-monospace,Menlo,monospace}
pre code{background:none;padding:0;color:inherit}
a{color:var(--accent);text-decoration:none}
.table-wrap{overflow-x:auto;margin:14px 0}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:#f1f4f8;font-weight:600;white-space:nowrap}
tr:hover td{background:#fafbfd}
blockquote{margin:12px 0;padding:10px 14px;border-left:3px solid var(--accent);background:#eff6ff;color:#1e40af}
footer{margin-top:22px;color:var(--muted);font-size:12px;text-align:center}
@media print{body{background:#fff}.wrap{max-width:none;padding:0}header,main{border:none;border-radius:0}}
</style>
</head>
<body>
<div class="wrap">
<header><h1>{{TITLE}}</h1><div class="meta">生成时间：{{GENERATED_AT}} · 本地 Lighthouse 实测 + 规则引擎 + AI 归因 · 实验室与真实用户数据分离呈现</div></header>
<main>{{CONTENT}}</main>
<footer>web-perf-audit-skill · 结论为实验室口径，需结合 CrUX / RUM 真实用户数据验证</footer>
</div>
</body>
</html>
