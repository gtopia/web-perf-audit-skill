#!/usr/bin/env python3
"""Merge Lighthouse collect.json + probe.json + optional CrUX into WPERF-* findings and reports.

Pass 1: --collect ... --probe ... [--crux ...] --out-dir <dir>
        -> findings.json, ai-bundle.json
Pass 2: --findings <dir>/findings.json [--ai-analysis <dir>/ai-analysis.json]
        --collect ... --probe ... --out-dir <dir>
        -> 体检报告.md, 整改清单.md, 体检报告.html
"""

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKS_PATH = os.path.join(BASE_DIR, 'references', 'checks.json')
TPL_PATH = os.path.join(BASE_DIR, 'assets', 'report.html.tpl')

SEVERITY_ORDER = {'Blocker': 0, 'Critical': 1, 'High': 2, 'Medium': 3, 'Low': 4}
STATUS_ORDER = {'fail': 0, 'unknown': 1, 'unable': 2, 'na': 3, 'pass': 4}


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def fmt_ms(v):
    if v is None: return '—'
    return f'{v:.0f} ms' if v < 1000 else f'{v/1000:.2f} s'


def fmt_bytes(v):
    if v is None: return '—'
    if v < 1024: return f'{int(v)} B'
    if v < 1024 * 1024: return f'{v/1024:.1f} KB'
    return f'{v/1024/1024:.2f} MB'


def short(u, n=120):
    s = str(u)
    return s if len(s) <= n else s[:n] + '…'


def audit(lhr, key):
    return (lhr.get('audits') or {}).get(key)


def items_of(a):
    if not a: return []
    d = a.get('details') or {}
    it = d.get('items')
    if isinstance(it, list): return it
    if isinstance(it, dict): return list(it.values())
    return []


def table_items(a):
    if not a: return []
    d = a.get('details') or {}
    it = d.get('items')
    return it if isinstance(it, list) else []


def checklist(a):
    if not a: return {}
    d = a.get('details') or {}
    it = d.get('items')
    return it if isinstance(it, dict) else {}


def has_real_items(items):
    """Ignore empty wrapper objects like {type:'table', items:[]}."""
    for x in items:
        if not isinstance(x, dict):
            return True
        if x.get('type') in ('table', 'list', 'checklist') and isinstance(x.get('items'), (list, dict)) and not x['items']:
            continue
        return True
    return False


def nested_list_items(a):
    """For 'list' details whose items are [{type:'checklist'|'table'|'node', ...}]."""
    out = []
    for it in table_items(a):
        if isinstance(it, dict):
            if isinstance(it.get('items'), dict):
                out.append({'type': 'checklist', 'items': it['items']})
            elif isinstance(it.get('items'), list):
                out.append({'type': 'table', 'items': it['items']})
            if it.get('type') == 'node':
                out.append({'type': 'node', **it})
    return out


def metric_value(ctx, key):
    return (ctx['collect'].get('metrics_summary') or {}).get(key, {}).get('p75')


def score_value(ctx):
    s = (ctx['collect'].get('score_summary') or {}).get('p50')
    return round(s * 100, 1) if isinstance(s, (int, float)) else None


def band_of(val, good, poor, lower_better=True):
    if val is None: return 'unknown'
    if lower_better:
        if val <= good: return 'good'
        if val >= poor: return 'poor'
        return 'needs_improvement'
    if val >= good: return 'good'
    if val <= poor: return 'poor'
    return 'needs_improvement'


def make_result(status, evidence=None, location=None, band=None, reason=None):
    return {'status': status, 'evidence': evidence or [], 'location': location or [], 'band': band, 'reason': reason}


# ---------------- Evaluators ----------------

def ev_metric_lhr(rule, ctx):
    p = rule['params']
    key = p['key']
    val = score_value(ctx) if key == '__score__' else metric_value(ctx, key)
    if val is None:
        return make_result('unknown', reason='LHR 未提供该指标')
    good, poor = (p['good'] * 100, p['poor'] * 100) if key == '__score__' else (p['good'], p['poor'])
    band = band_of(val, good, poor, lower_better=(key != '__score__'))
    status = 'pass' if band == 'good' else 'fail'
    unit = ' 分' if key == '__score__' else (' ' if key == 'cumulative-layout-shift' else ' ms')
    val_str = f'{val:.3f}' if key == 'cumulative-layout-shift' else (f'{val:.1f}' if key != '__score__' else f'{val:.0f}')
    ev = [f'实验室 p75 = {val_str}{unit}（良好阈值 {"≥" if key == "__score__" else "≤"}{good:g}，差阈值 {"≤" if key == "__score__" else "≥"}{poor:g}）']
    if key == 'largest-contentful-paint':
        bd = audit(ctx['lhr'], 'lcp-breakdown-insight')
        for it in nested_list_items(bd):
            if it['type'] == 'node' and it.get('snippet'):
                ev.append('LCP 元素: ' + short(it['snippet']))
            if it['type'] == 'table':
                parts = [f'{x.get("subpart")}={fmt_ms(x.get("duration"))}' for x in it['items'] if isinstance(x, dict)]
                if parts: ev.append('LCP 拆解（观测值，未含限速模拟）: ' + ', '.join(parts))
    return make_result(status, ev, band=band)


CRUX_ALIASES = {
    'INP': ['INTERACTION_TO_NEXT_PAINT', 'INP'],
    'LCP': ['LARGEST_CONTENTFUL_PAINT_MS', 'LCP', 'LARGEST_CONTENTFUL_PAINT'],
    'CLS': ['CUMULATIVE_LAYOUT_SHIFT', 'CLS'],
    'FCP': ['FIRST_CONTENTFUL_PAINT_MS', 'FCP', 'FIRST_CONTENTFUL_PAINT'],
}


def ev_metric_crux(rule, ctx):
    p = rule['params']
    crux = ctx['crux']
    if not crux or not crux.get('available'):
        reason = (crux or {}).get('reason') or (crux or {}).get('note') or '无 CrUX 真实用户数据'
        return make_result('unknown', reason=reason)
    metrics = crux.get('metrics') or {}
    entry = None
    for alias in CRUX_ALIASES.get(p['key'], [p['key']]):
        if alias in metrics:
            entry = metrics[alias]; break
    if not entry or entry.get('p75') is None:
        return make_result('unknown', reason=f'CrUX 无 {p["key"]} 指标')
    val = entry['p75']
    if p['key'] == 'CLS' and val > 1: val = val / 1000.0
    band = band_of(val, p['good'], p['poor'])
    status = 'pass' if band == 'good' else 'fail'
    ev = [f'CrUX ({crux.get("source")}) {p["key"]} p75 = {val:.3f}' if p['key'] == 'CLS'
          else f'CrUX ({crux.get("source")}) {p["key"]} p75 = {fmt_ms(val)}']
    return make_result(status, ev, band=band)


def ev_lhr_render_blocking(rule, ctx):
    a = audit(ctx['lhr'], 'render-blocking-insight') or audit(ctx['lhr'], 'render-blocking-resources')
    if not a: return make_result('unknown', reason='LHR 未提供渲染阻塞审计')
    items = table_items(a)
    if not items or (a.get('score') == 1 and not any((x.get('wastedMs') or 0) > 100 for x in items)):
        return make_result('pass', ['未发现显著渲染阻塞资源'])
    ev, loc = [], []
    for x in items[:6]:
        u = x.get('url') or ''
        loc.append(u)
        ev.append(f'{short(u)} · {fmt_bytes(x.get("totalBytes"))} · 阻塞 {fmt_ms(x.get("wastedMs"))}')
    return make_result('fail', ev, loc)


def ev_lhr_audit(rule, ctx):
    key = rule['params']['key']
    a = audit(ctx['lhr'], key)
    if not a: return make_result('unknown', reason=f'LHR 未提供 {key}（当前审计配置或页面不适用）')
    mode = a.get('scoreDisplayMode')
    if mode == 'notApplicable': return make_result('na', reason='不适用')
    items = table_items(a)
    score = a.get('score')
    real = has_real_items(items)
    if score == 1 and not real:
        return make_result('pass', [f'{a.get("displayValue") or key} 未发现可优化项'])
    if score is not None and score >= 0.9 and not real:
        return make_result('pass', [f'{key} 得分 {score}'])
    ev = []
    if a.get('displayValue'): ev.append(f'{a.get("displayValue")}')
    for k, v in checklist(a).items():
        if isinstance(v, dict) and v.get('value') is False:
            ev.append(f'未通过: {v.get("label") or k}')
    for sub in nested_list_items(a):
        if sub['type'] == 'checklist':
            for k, v in sub['items'].items():
                if isinstance(v, dict) and v.get('value') is False:
                    ev.append(f'未通过: {v.get("label") or k}')
    loc = []
    for x in items[:6]:
        if isinstance(x, dict):
            u = x.get('url') or x.get('nodeLabel') or ''
            if u: loc.append(str(u))
            bits = [f'{k}={v}' for k, v in x.items() if k in ('url', 'wastedMs', 'wastedBytes', 'totalBytes', 'transferSize', 'mainThreadTime', 'nodeLabel', 'subpart', 'duration') and v]
            if bits: ev.append(', '.join(bits)[:180])
    if not ev: ev.append(f'{key} 得分 {score}（<0.9）')
    return make_result('fail', ev, loc)


def ev_lhr_critical_chains(rule, ctx):
    a = audit(ctx['lhr'], 'network-dependency-tree-insight')
    if not a: return make_result('unknown', reason='LHR 未提供 network-dependency-tree-insight')
    ev, loc = [], []
    for x in table_items(a):
        v = x.get('value') or {}
        if isinstance(v, dict) and v.get('type') == 'network-tree':
            dur = (v.get('longestChain') or {}).get('duration')
            if dur: ev.append(f'最长依赖链观测耗时 {fmt_ms(dur)}')
            chains = v.get('chains') or {}
            for root in chains.values():
                stack = [root]
                depth = 0
                while stack:
                    node = stack.pop()
                    depth += 1
                    u = node.get('url')
                    if u:
                        loc.append(u)
                        if depth <= 3: ev.append('  ' * (depth - 1) + f'↳ {short(u)} ({fmt_bytes(node.get("transferSize"))})')
                    stack.extend(list((node.get('children') or {}).values()))
    if not ev:
        return make_result('pass' if a.get('score') == 1 else 'fail', ['依赖树未发现明显串行链'] if a.get('score') == 1 else ['network-dependency-tree-insight 得分 <1'])
    status = 'fail' if a.get('score') is not None and a['score'] < 1 else 'pass'
    return make_result(status, ev, list(dict.fromkeys(loc))[:6])


def ev_lhr_dom_size(rule, ctx):
    a = audit(ctx['lhr'], 'dom-size-insight')
    counts = {}
    if a:
        for x in table_items(a):
            v = x.get('value')
            if isinstance(v, dict): v = v.get('value')
            counts[x.get('statistic')] = v
    nodes = counts.get('Total elements') or (audit(ctx['lhr'], 'diagnostics') or {}).get('details', {}).get('items', [{}])[0].get('numNodes')
    depth = counts.get('DOM depth')
    if nodes is None: return make_result('unknown', reason='LHR 未提供 DOM 规模')
    ev = [f'DOM 元素数 {nodes}' + (f'，最大深度 {depth}' if depth else '')]
    status = 'fail' if nodes > 1500 or (depth and depth > 32) else 'pass'
    return make_result(status, ev)


def ev_lhr_lcp_discovery(rule, ctx):
    a = audit(ctx['lhr'], 'lcp-discovery-insight')
    if not a: return make_result('unknown', reason='LHR 未提供 lcp-discovery-insight')
    ev = []
    for sub in nested_list_items(a):
        if sub['type'] == 'checklist':
            for k, v in sub['items'].items():
                if isinstance(v, dict) and v.get('value') is False:
                    ev.append(v.get('label') or k)
        elif sub['type'] == 'node' and sub.get('snippet'):
            ev.append('LCP 元素: ' + short(sub['snippet']))
    status = 'pass' if a.get('score') == 1 and not ev else 'fail'
    if status == 'pass': ev = ['LCP 资源可被及时高优先级发现']
    return make_result(status, ev)


def ev_lhr_preconnect(rule, ctx):
    probe = ctx['probe']
    hints = probe.get('hints') or {}
    preconnected = {urllib.parse.urlsplit(x['href']).hostname for x in hints.get('preconnect', []) if x.get('href')}
    third_origins = {urllib.parse.urlsplit(x['url']).hostname for x in probe.get('static_assets', [])
                     if x.get('third_party') and x.get('type') in ('script', 'stylesheet', 'font', 'image')}
    third_origins.discard(None)
    missing = sorted(third_origins - preconnected)
    if not third_origins: return make_result('na', reason='未发现首屏关键第三方源')
    if missing:
        return make_result('fail', [f'第三方源未预连接: {", ".join(missing[:6])}'], missing)
    return make_result('pass', [f'关键第三方源已预连接: {", ".join(sorted(third_origins)[:6])}'])


def ev_lhr_lazy_images(rule, ctx):
    probe = ctx['probe']
    imgs = probe.get('images') or []
    unsized_big = [i for i in imgs if not i.get('lazy') and i.get('absolute_url')]
    a = audit(ctx['lhr'], 'offscreen-images') or audit(ctx['lhr'], 'image-delivery-insight')
    ev = []
    if a and a.get('displayValue'): ev.append(a['displayValue'])
    # Heuristic: first 2 images are assumed above-the-fold; remaining non-lazy images are candidates.
    extra = [i['absolute_url'] for i in unsized_big[2:]]
    if extra:
        ev.append(f'首屏之后仍有 {len(extra)} 张图片未声明 loading="lazy"（示例: {short(extra[0])}）')
    if extra or (a and a.get('score') is not None and a['score'] < 0.9):
        return make_result('fail', ev, extra[:5])
    return make_result('pass', ev or ['非首屏图片已声明懒加载或数量很少'])


def ev_lhr_redirects(rule, ctx):
    a = audit(ctx['lhr'], 'redirects')
    items = table_items(a)
    chk = checklist(audit(ctx['lhr'], 'document-latency-insight'))
    probe_chain = ctx['probe'].get('redirect_chain') or []
    if items or probe_chain or chk.get('noRedirects', {}).get('value') is False:
        urls = [x.get('url') for x in items if isinstance(x, dict) and x.get('url')] + [c.get('url') for c in probe_chain]
        return make_result('fail', [f'检测到 {max(len(items), len(probe_chain))} 跳重定向'] + [short(u) for u in urls[:4]], urls[:4])
    return make_result('pass', ['未检测到重定向链'])


def ev_lhr_modern_http(rule, ctx):
    a = audit(ctx['lhr'], 'modern-http-insight') or audit(ctx['lhr'], 'uses-http2')
    reqs = table_items(audit(ctx['lhr'], 'network-requests'))
    protocols = sorted({r.get('protocol') for r in reqs if r.get('protocol')})
    if a and a.get('score') == 1 and not any('http/1' in (p or '') for p in protocols):
        return make_result('pass', [f'协议: {", ".join(protocols)}'])
    if a and a.get('score') == 0 or any('http/1' in (p or '') for p in protocols):
        return make_result('fail', [f'存在 HTTP/1.x 请求，协议列表: {", ".join(protocols)}'])
    return make_result('unknown', reason='未获取协议信息')


def ev_lhr_unsized_images(rule, ctx):
    a = audit(ctx['lhr'], 'unsized-images')
    items = table_items(a)
    if items:
        loc = [x.get('url') or x.get('node', {}).get('snippet', '') for x in items[:6]]
        return make_result('fail', [f'{len(items)} 张图片未声明尺寸'] + [short(u) for u in loc[:4]], loc)
    imgs = [i for i in ctx['probe'].get('images', []) if not i.get('sized') and i.get('absolute_url')]
    if imgs:
        return make_result('fail', [f'{len(imgs)} 张图片缺少 width/height: {short(imgs[0]["absolute_url"])}'], [i['absolute_url'] for i in imgs[:5]])
    return make_result('pass', ['图片均已声明尺寸'])


def ev_lhr_image_delivery(rule, ctx):
    a = audit(ctx['lhr'], 'image-delivery-insight')
    if not a: return make_result('unknown', reason='LHR 未提供 image-delivery-insight')
    items = table_items(a)
    wasted = (a.get('details') or {}).get('debugData', {}).get('wastedBytes', 0)
    if items or wasted > 0 or a.get('score') == 0:
        ev = [f'预计图片可节省 {fmt_bytes(wasted)}']
        loc = []
        for x in items[:5]:
            u = x.get('url') or ''
            loc.append(u)
            ev.append(f'{short(u)} · 资源 {fmt_bytes(x.get("totalBytes"))} · 可省 {fmt_bytes(x.get("wastedBytes"))}')
        return make_result('fail', ev, loc)
    return make_result('pass', ['图片格式与尺寸交付无明显浪费'])


def ev_lhr_font_display(rule, ctx):
    a = audit(ctx['lhr'], 'font-display-insight')
    if not a: return make_result('na', reason='页面未使用自定义字体或 LHR 未提供该审计')
    items = table_items(a)
    if items or a.get('score') == 0:
        return make_result('fail', [short(x.get('url')) + f' 可省 {fmt_ms(x.get("wastedMs"))}' for x in items[:5]], [x.get('url') for x in items[:5]])
    return make_result('pass', ['font-display 策略无明显问题'])


def ev_lhr_unused_js(rule, ctx):
    a = audit(ctx['lhr'], 'unused-javascript') or audit(ctx['lhr'], 'unused-javascript-insight')
    if not a: return make_result('unknown', reason='LHR 未提供未使用 JS 审计')
    items = table_items(a)
    wasted = sum((x.get('wastedBytes') or 0) for x in items)
    if items and wasted > 5000:
        return make_result('fail', [f'未使用 JS 约 {fmt_bytes(wasted)}'] + [f'{short(x.get("url"))} · 可省 {fmt_bytes(x.get("wastedBytes"))}' for x in items[:4]],
                           [x.get('url') for x in items[:5]])
    return make_result('pass', ['未发现大量未使用 JS'])


def ev_lhr_long_tasks(rule, ctx):
    a = audit(ctx['lhr'], 'long-tasks')
    items = table_items(a)
    longs = [x for x in items if (x.get('duration') or 0) > 50]
    if longs:
        total = sum(x['duration'] for x in longs)
        ev = [f'{len(longs)} 个长任务，累计 {fmt_ms(total)}（>50ms）']
        ev += [f'{short(x.get("url"))} · {fmt_ms(x.get("duration"))}' for x in longs[:4]]
        return make_result('fail', ev, [x.get('url') for x in longs[:4] if x.get('url')])
    return make_result('pass', ['未发现 >50ms 长任务'])


def ev_lhr_third_parties(rule, ctx):
    a = audit(ctx['lhr'], 'third-parties-insight') or audit(ctx['lhr'], 'third-party-summary')
    if not a: return make_result('unknown', reason='LHR 未提供第三方脚本审计')
    items = table_items(a)
    heavy = [x for x in items if (x.get('mainThreadTime') or x.get('blockingTime') or 0) > 50 or (x.get('transferSize') or 0) > 50000]
    if heavy:
        ev = [f'{x.get("entity")} · 主线程 {fmt_ms(x.get("mainThreadTime"))} · 传输 {fmt_bytes(x.get("transferSize"))}' for x in heavy[:5]]
        return make_result('fail', ev, [x.get('entity') for x in heavy[:5]])
    return make_result('pass', ['第三方脚本开销较低或不存在（黑盒脚本仍需结合 RUM 验证）'])


def ev_lhr_duplicated_js(rule, ctx):
    a = audit(ctx['lhr'], 'duplicated-javascript-insight')
    if not a: return make_result('na', reason='LHR 未提供重复 JS 审计')
    items = table_items(a)
    if items or a.get('score') == 0:
        return make_result('fail', [short(json.dumps(x, ensure_ascii=False))[:180] for x in items[:4]])
    return make_result('pass', ['未发现重复 JS 模块'])


def ev_lhr_legacy_js(rule, ctx):
    a = audit(ctx['lhr'], 'legacy-javascript-insight')
    if not a: return make_result('na', reason='LHR 未提供旧语法审计')
    items = table_items(a)
    wasted = (a.get('details') or {}).get('debugData', {}).get('wastedBytes', 0)
    if items or (a.get('score') or 1) < 0.9:
        return make_result('fail', [f'旧语法/多余 polyfill 预计可省 {fmt_bytes(wasted)}'] + [short(x.get('url')) for x in items[:4]], [x.get('url') for x in items[:4]])
    return make_result('pass', ['无明显旧语法转译浪费'])


def ev_lhr_total_byte_weight(rule, ctx):
    a = audit(ctx['lhr'], 'total-byte-weight')
    if not a: return make_result('unknown', reason='LHR 未提供总字节审计')
    total = a.get('numericValue') or (a.get('details') or {}).get('debugData', {}).get('totalBytes')
    ev = [f'首屏总传输 {fmt_bytes(total)}']
    status = 'fail' if total and total > 1_000_000 else 'pass'
    return make_result(status, ev)


def ev_lhr_cache(rule, ctx):
    a = audit(ctx['lhr'], 'cache-insight')
    if not a: return make_result('unknown', reason='LHR 未提供缓存审计')
    items = table_items(a)
    wasted = (a.get('details') or {}).get('debugData', {}).get('wastedBytes', 0)
    if items or wasted > 0:
        return make_result('fail', [f'缓存 TTL 不足，重复访问预计浪费 {fmt_bytes(wasted)}'] +
                           [f'{short(x.get("url"))} · TTL {fmt_ms(x.get("cacheLifetimeMs"))}' for x in items[:4]],
                           [x.get('url') for x in items[:4]])
    return make_result('pass', ['静态资源缓存策略合理'])


def ev_lhr_cls_culprits(rule, ctx):
    a = audit(ctx['lhr'], 'cls-culprits-insight')
    if not a: return make_result('unknown', reason='LHR 未提供 CLS 位移源审计')
    subs = nested_list_items(a)
    culprits = [s for s in subs if s['type'] == 'node']
    if culprits or (a.get('score') or 1) < 0.9:
        ev = [short(c.get('snippet')) for c in culprits[:5]]
        return make_result('fail', ev or ['检测到布局位移'], [c.get('selector') for c in culprits[:5]])
    return make_result('pass', ['未检测到明显布局位移源'])


def ev_lhr_forced_reflow(rule, ctx):
    return ev_lhr_audit({'params': {'key': 'forced-reflow-insight'}}, ctx)


def ev_lhr_non_composited_animations(rule, ctx):
    a = audit(ctx['lhr'], 'non-composited-animations')
    if not a: return make_result('na', reason='页面无非合成动画或未提供审计')
    items = table_items(a)
    if items or a.get('score') == 0:
        return make_result('fail', [short(json.dumps(x, ensure_ascii=False))[:180] for x in items[:4]])
    return make_result('pass', ['动画均使用合成层友好属性'])


# ---------------- Probe evaluators ----------------

def ev_probe_blocking_scripts(rule, ctx):
    blocking = [s for s in ctx['probe'].get('scripts', []) if s.get('blocking')]
    if blocking:
        return make_result('fail', [f'{len(blocking)} 个同步阻塞脚本: ' + ', '.join(short(s['src']) for s in blocking[:4])],
                           [s.get('absolute_url') for s in blocking[:6]])
    return make_result('pass', ['未发现同步阻塞外部脚本'])


def ev_probe_script_defer(rule, ctx):
    tp = [s for s in ctx['probe'].get('scripts', []) if s.get('third_party') and s.get('blocking')]
    if tp:
        return make_result('fail', [f'{len(tp)} 个第三方脚本缺少 async/defer'] + [short(s['src']) for s in tp[:4]],
                           [s.get('absolute_url') for s in tp[:5]])
    return make_result('pass' if ctx['probe'].get('scripts') else 'na', ['第三方脚本已声明异步加载' if ctx['probe'].get('scripts') else '无外部第三方脚本'])


def ev_probe_html_size(rule, ctx):
    p = rule['params']
    n = ctx['probe'].get('html', {}).get('bytes', 0)
    status = 'fail' if n > p['warn'] else 'pass'
    return make_result(status, [f'HTML {fmt_bytes(n)}（提示阈值 {fmt_bytes(p["warn"])}，严重阈值 {fmt_bytes(p["fail"])}）'])


def ev_probe_dom_size(rule, ctx):
    n = ctx['probe'].get('html', {}).get('element_count', 0)
    depth = ctx['probe'].get('html', {}).get('max_depth', 0)
    status = 'fail' if n > 1500 or depth > 32 else 'pass'
    return make_result(status, [f'静态 DOM 元素 {n}，最大深度 {depth}'])


def ev_probe_empty_src_href(rule, ctx):
    n = ctx['probe'].get('html', {}).get('empty_src_href', 0)
    return make_result('fail' if n else 'pass', [f'发现 {n} 处空 src/href 属性'])


def ev_probe_iframe_table(rule, ctx):
    h = ctx['probe'].get('html', {})
    ifr, tbl = h.get('iframe_count', 0), h.get('table_count', 0)
    return make_result('fail' if ifr or tbl else 'pass', [f'iframe {ifr} 个，table {tbl} 个'])


def ev_probe_lcp_preload(rule, ctx):
    preloads = (ctx['probe'].get('hints') or {}).get('preload', [])
    has_image = any((x.get('as') or '') == 'image' for x in preloads)
    has_font = any((x.get('as') or '') == 'font' for x in preloads)
    imgs = ctx['probe'].get('images') or []
    if imgs and not has_image:
        return make_result('fail', ['未检测到图片 preload 声明（LCP 主图需高优先级发现）'], [imgs[0].get('absolute_url')])
    if has_image or has_font:
        return make_result('pass', ['存在关键资源 preload 声明'])
    return make_result('na', reason='页面无图片或字体资源')


def ev_probe_preconnect(rule, ctx):
    return ev_lhr_preconnect(rule, ctx)


def ev_probe_redirect_chain(rule, ctx):
    chain = ctx['probe'].get('redirect_chain') or []
    if chain:
        return make_result('fail', [f'{len(chain)} 跳重定向: ' + ' → '.join(short(c['url']) for c in chain[:4])],
                           [c['url'] for c in chain])
    return make_result('pass', ['入口 URL 无重定向'])


def ev_probe_third_party_origins(rule, ctx):
    w = rule['params']['warn']
    hosts = sorted({urllib.parse.urlsplit(a['url']).hostname for a in ctx['probe'].get('static_assets', []) if a.get('third_party') and urllib.parse.urlsplit(a['url']).hostname})
    status = 'fail' if len(hosts) > w else 'pass'
    return make_result(status, [f'抽样静态资源涉及 {len(hosts)} 个第三方域名: {", ".join(hosts[:8])}'], hosts)


def ev_probe_image_format(rule, ctx):
    imgs = ctx['probe'].get('images') or []
    legacy = [i for i in imgs if i.get('ext') in ('.png', '.jpg', '.jpeg', '.gif')]
    if legacy:
        return make_result('fail', [f'{len(legacy)} 张图片为传统格式（PNG/JPEG/GIF），示例: {short(legacy[0]["absolute_url"])}'],
                           [i.get('absolute_url') for i in legacy[:5]])
    return make_result('pass' if imgs else 'na', ['图片已使用现代格式或由 <picture> 提供'])


def ev_probe_image_dimensions(rule, ctx):
    imgs = ctx['probe'].get('images') or []
    unsized = [i for i in imgs if not i.get('sized') and i.get('absolute_url')]
    if unsized:
        return make_result('fail', [f'{len(unsized)} 张图片缺少 width/height: {short(unsized[0]["absolute_url"])}'],
                           [i.get('absolute_url') for i in unsized[:5]])
    return make_result('pass' if imgs else 'na', ['图片均已声明尺寸'])


def ev_probe_responsive_images(rule, ctx):
    imgs = ctx['probe'].get('images') or []
    big = [i for i in imgs if not i.get('srcset') and (i.get('bytes') or 0) > 100000]
    if big:
        return make_result('fail', [f'{len(big)} 张大图未提供 srcset: {short(big[0]["absolute_url"])} ({fmt_bytes(big[0]["bytes"])})'],
                           [i.get('absolute_url') for i in big[:5]])
    return make_result('pass' if imgs else 'na', ['未发现缺少 srcset 的大图'])


def ev_probe_hero_image_size(rule, ctx):
    w = rule['params']['warn']
    imgs = [i for i in ctx['probe'].get('images', []) if i.get('bytes')]
    biggest = max(imgs, key=lambda x: x['bytes']) if imgs else None
    if not biggest: return make_result('unknown', reason='未采样到图片字节')
    status = 'fail' if biggest['bytes'] > w else 'pass'
    return make_result(status, [f'最大采样图片 {short(biggest["absolute_url"])} · {fmt_bytes(biggest["bytes"])}（提示阈值 {fmt_bytes(w)}）'], [biggest['absolute_url']])


def ev_probe_favicon(rule, ctx):
    icons = (ctx['probe'].get('hints') or {}).get('icon', [])
    if not icons:
        return make_result('fail', ['未检测到 favicon 声明'])
    return make_result('pass', [f'favicon: {short(icons[0]["href"])}'])


def ev_probe_lazy_below_fold(rule, ctx):
    imgs = ctx['probe'].get('images') or []
    below = [i for i in imgs[2:] if not i.get('lazy') and i.get('absolute_url')]
    if below:
        return make_result('fail', [f'{len(below)} 张首屏之后图片未声明 loading="lazy"'], [i.get('absolute_url') for i in below[:5]])
    return make_result('pass' if len(imgs) > 2 else 'na', ['视口外图片已声明懒加载'])


def ev_probe_font_woff2(rule, ctx):
    fonts = ctx['probe'].get('fonts') or {}
    if not fonts.get('faces'): return make_result('na', reason='未检测到 @font-face 声明')
    bad = [f for f in fonts['faces'] if f['formats'] and 'woff2' not in f['formats']]
    if bad or not fonts.get('has_woff2'):
        return make_result('fail', [f'{len(bad or fonts["faces"])} 个字体声明缺少 WOFF2'])
    return make_result('pass', ['字体均提供 WOFF2 格式'])


def ev_probe_font_display(rule, ctx):
    fonts = ctx['probe'].get('fonts') or {}
    if not fonts.get('faces'): return make_result('na', reason='未检测到 @font-face 声明')
    if not fonts.get('all_have_font_display'):
        missing = [f.get('family') for f in fonts['faces'] if not f.get('font_display')]
        return make_result('fail', [f'缺少 font-display 的字体: {", ".join(str(m) for m in missing[:5])}'])
    return make_result('pass', ['所有 @font-face 已声明 font-display'])


def ev_probe_font_unicode_range(rule, ctx):
    fonts = ctx['probe'].get('fonts') or {}
    if not fonts.get('faces'): return make_result('na', reason='未检测到 @font-face 声明')
    return make_result('pass' if fonts.get('has_unicode_range') else 'fail',
                       ['已使用 unicode-range 分片' if fonts.get('has_unicode_range') else '自定义字体未使用 unicode-range 分片，可能下载大量无用字符'])


def ev_probe_font_count(rule, ctx):
    fonts = ctx['probe'].get('fonts') or {}
    n = fonts.get('family_count', 0)
    w = rule['params']['warn']
    return make_result('fail' if n > w else 'pass', [f'字体家族数 {n}（建议 ≤{w}）: {", ".join(fonts.get("families", [])[:6])}'])


def ev_probe_font_preload(rule, ctx):
    fonts = ctx['probe'].get('fonts') or {}
    if not fonts.get('faces'): return make_result('na', reason='未检测到 @font-face 声明')
    pre = [x for x in (ctx['probe'].get('hints') or {}).get('preload', []) if (x.get('as') or '') == 'font']
    return make_result('pass' if pre else 'fail', ['已声明字体 preload' if pre else '首屏自定义字体未声明 preload'])


def ev_probe_font_size_adjust(rule, ctx):
    fonts = ctx['probe'].get('fonts') or {}
    if not fonts.get('faces'): return make_result('na', reason='未检测到 @font-face 声明')
    return make_result('pass' if fonts.get('has_size_adjust') else 'fail',
                       ['已声明 size-adjust 回退度量' if fonts.get('has_size_adjust') else '未声明 size-adjust，字体切换可能触发 CLS'])


def ev_probe_third_party_font(rule, ctx):
    hosts = (ctx['probe'].get('fonts') or {}).get('third_party_hosts') or []
    if hosts:
        return make_result('fail', [f'第三方字体域名: {", ".join(hosts[:6])}'], hosts)
    return make_result('pass' if (ctx['probe'].get('fonts') or {}).get('faces') else 'na', ['字体自托管或系统字体'])


def ev_probe_compression(rule, ctx):
    assets = [ctx['probe'].get('http', {})] + [a for a in ctx['probe'].get('static_assets', []) if a.get('type') in ('script', 'stylesheet')]
    text_assets = [a for a in assets if a.get('content_type') and ('text' in a['content_type'] or 'javascript' in a['content_type'] or 'css' in a['content_type'])]
    uncompressed = [a for a in text_assets if not a.get('compressed') and (a.get('bytes') or 0) > 500]
    if uncompressed:
        return make_result('fail', [f'{len(uncompressed)} 个文本资源未启用压缩（示例: {short(uncompressed[0].get("url") or "HTML 主文档")} · {fmt_bytes(uncompressed[0].get("bytes"))}）'])
    return make_result('pass' if text_assets else 'unknown', ['采样文本资源均已压缩'])


def ev_probe_cache_control(rule, ctx):
    assets = [a for a in ctx['probe'].get('static_assets', []) if a.get('type') in ('script', 'stylesheet', 'image', 'font')]
    if not assets: return make_result('unknown', reason='未采样到静态资源')
    no_cache = [a for a in assets if not a.get('cache_control') or not a.get('immutable')]
    if no_cache:
        return make_result('fail', [f'{len(no_cache)}/{len(assets)} 个静态资源缺少长缓存策略，示例: {short(no_cache[0]["url"])} · {no_cache[0].get("cache_control") or "无 Cache-Control"}'],
                           [a['url'] for a in no_cache[:5]])
    return make_result('pass', ['采样静态资源均有长缓存策略'])


def ev_probe_cdn(rule, ctx):
    h = ctx['probe'].get('http', {})
    hint = h.get('cdn_hint')
    return make_result('pass' if hint else 'unknown',
                       [f'响应头提示: {short(hint, 80)}' if hint else '响应头未见明确 CDN 标识，需结合托管平台/CDN 控制台确认'],
                       reason=None if hint else 'HTTP 响应头无法确认 CDN 边缘分发，需人工确认')


def ev_probe_static_cookie(rule, ctx):
    assets = [a for a in ctx['probe'].get('static_assets', []) if a.get('set_cookie')]
    if assets:
        return make_result('fail', [f'{len(assets)} 个静态资源响应携带 Set-Cookie'] + [short(a['url']) for a in assets[:4]], [a['url'] for a in assets[:4]])
    return make_result('pass', ['采样静态资源未下发 Cookie'])


def ev_probe_service_worker(rule, ctx):
    return make_result('unknown', reason='静态探针不执行 JS，Service Worker 注册状态需在浏览器或站点代码中确认')


def ev_probe_viewport(rule, ctx):
    return make_result('pass' if ctx['probe'].get('html', {}).get('viewport') else 'fail',
                       ['已声明 viewport' if ctx['probe'].get('html', {}).get('viewport') else '缺少 <meta name="viewport"> 声明'])


def ev_probe_sync_third_party(rule, ctx):
    head_tp = [s for s in ctx['probe'].get('scripts', []) if s.get('third_party') and s.get('in_head') and s.get('blocking')]
    if head_tp:
        return make_result('fail', [f'{len(head_tp)} 个第三方同步脚本位于 <head>: ' + ', '.join(short(s['src']) for s in head_tp[:4])],
                           [s.get('absolute_url') for s in head_tp[:5]])
    tp = [s for s in ctx['probe'].get('scripts', []) if s.get('third_party')]
    if tp:
        return make_result('pass', [f'{len(tp)} 个第三方脚本均未在 <head> 同步阻塞'])
    return make_result('na', reason='未检测到外部第三方脚本')


def ev_probe_bundle_size(rule, ctx):
    w = rule['params']['warn']
    scripts = [a for a in ctx['probe'].get('static_assets', []) if a.get('type') == 'script']
    big = [a for a in scripts if (a.get('bytes') or 0) > w]
    if big:
        biggest = max(big, key=lambda x: x['bytes'])
        return make_result('fail', [f'{len(big)} 个单脚本超过 {fmt_bytes(w)}，最大: {short(biggest["url"])} · {fmt_bytes(biggest["bytes"])}'],
                           [a['url'] for a in big[:5]])
    if scripts: return make_result('pass', [f'采样 {len(scripts)} 个脚本均小于 {fmt_bytes(w)}'])
    return make_result('unknown', reason='未采样到脚本字节')


def ev_probe_inline_long_task(rule, ctx):
    doc_url = ctx['collect'].get('finalUrl') or ctx['collect'].get('url')
    items = table_items(audit(ctx['lhr'], 'long-tasks'))
    inline = [x for x in items if (x.get('duration') or 0) > 50 and (x.get('url') == doc_url or '<anonymous>' in str(x.get('url')))]
    if inline:
        return make_result('fail', [f'{len(inline)} 个长任务来自内联脚本，最长 {fmt_ms(max(x["duration"] for x in inline))}'])
    samples = ctx['probe'].get('inline_script_samples') or []
    if any(re.search(r'while\s*\(|for\s*\(', s) for s in samples):
        return make_result('fail', ['内联脚本含循环逻辑，需结合长任务列表确认是否阻塞主线程'])
    return make_result('pass', ['未发现内联脚本引发的长任务'])


def ev_owner_crux(rule, ctx):
    crux = ctx['crux'] or {}
    if crux.get('available'):
        return make_result('pass', [f'已获取 CrUX 真实用户 p75（{crux.get("source")}）'])
    return make_result('unknown', reason=crux.get('reason') or crux.get('note') or '未提供 PSI_API_KEY，未采集真实用户数据；建议提供 Key 或接入 web-vitals RUM')


def ev_owner_baseline_control(rule, ctx):
    ctrl = ctx['probe'].get('control_site') or {}
    if ctrl.get('response_time_ms') is not None:
        return make_result('pass', [f'对照站 {short(ctrl.get("url"))} 响应 {fmt_ms(ctrl["response_time_ms"])}；目标站主文档 {fmt_ms((ctx["probe"].get("http") or {}).get("response_time_ms"))}'])
    return make_result('unknown', reason=ctrl.get('error') or '未测对照站；量线上前应同时量一个公认很快的对照站以排除本机网络偏差')


def ev_owner_open_to_usable(rule, ctx):
    return make_result('unknown', reason='需站长定义核心操作的「打开到能用」判定表达式，并用冷缓存 ≥10 次测 p75；骨架屏不算能用')


def ev_owner_ratchet(rule, ctx):
    return make_result('unknown', reason='需将本次 p75 记为上限，在 CI 中接入同口径复检与视觉/功能/SEO 护栏')


def ev_probe_layout_reserved(rule, ctx):
    unsized = [i for i in ctx['probe'].get('images', []) if not i.get('sized') and i.get('absolute_url')]
    if unsized:
        return make_result('fail', [f'{len(unsized)} 张图片未预留尺寸（动态内容占位亦需核查）'])
    return make_result('pass', ['图片已预留尺寸；动态嵌入容器需结合 CLS 位移源复核'])


EVALUATORS = {name[3:]: fn for name, fn in list(globals().items()) if name.startswith('ev_') and callable(fn)}


def build_context(collect, probe, crux, lhr):
    return {'collect': collect, 'probe': probe, 'crux': crux or probe.get('crux') or {}, 'lhr': lhr}


def evaluate_rules(checks, ctx):
    findings = []
    for rule in checks['rules']:
        fn = EVALUATORS.get(rule['evaluator'])
        if not fn:
            res = make_result('unknown', reason=f'缺少判定器 {rule["evaluator"]}')
        else:
            try:
                res = fn(rule, ctx)
            except Exception as e:
                res = make_result('unable', reason=f'判定器异常: {type(e).__name__}: {str(e)[:120]}')
        status = res['status']
        src_label = {'lab': '实验室', 'probe': '静态/HTTP 探针', 'field': '真实用户 CrUX', 'owner': '需人工确认'}.get(rule['source'], rule['source'])
        findings.append({
            'id': rule['id'], 'domain': rule['domain'], 'name': rule['name'],
            'severity': rule['severity'], 'metric': rule['metric'], 'source': rule['source'],
            'data_source': src_label, 'evaluator': rule['evaluator'],
            'status': status, 'band': res.get('band'), 'reason': res.get('reason'),
            'location': res['location'], 'evidence': res['evidence'],
            'root_cause': rule['root_cause'], 'fix': rule['fix'],
            'gain': rule['gain'], 'verify': rule['verify'], 'ref': rule.get('ref'),
        })
    findings.sort(key=lambda f: (STATUS_ORDER.get(f['status'], 9), SEVERITY_ORDER.get(f['severity'], 9), f['id']))
    return findings


def core_metric_rows(collect, crux):
    lab = collect.get('metrics_summary') or {}
    score = (collect.get('score_summary') or {}).get('p50')
    rows = [
        ('LCP', 'largest-contentful-paint', 2500, 4000, 'LCP'),
        ('FCP', 'first-contentful-paint', 1800, 3000, 'FCP'),
        ('TBT（INP 实验室代理）', 'total-blocking-time', 200, 600, None),
        ('CLS', 'cumulative-layout-shift', 0.1, 0.25, 'CLS'),
        ('TTFB', 'server-response-time', 800, 1800, None),
        ('Speed Index', 'speed-index', 3400, 5800, None),
    ]
    out = []
    for label, key, good, poor, crux_key in rows:
        m = lab.get(key, {})
        p50, p75 = m.get('p50'), m.get('p75')
        b = band_of(p75, good, poor) if p75 is not None else 'unknown'
        field_val = None
        if crux and crux.get('available') and crux_key:
            for alias in CRUX_ALIASES.get(crux_key, [crux_key]):
                e = (crux.get('metrics') or {}).get(alias)
                if e and e.get('p75') is not None:
                    field_val = e['p75']
                    if crux_key == 'CLS' and field_val > 1: field_val /= 1000.0
                    break
        out.append({
            'label': label, 'lab_p50': p50, 'lab_p75': p75, 'good': good, 'poor': poor,
            'lab_band': b, 'field_p75': field_val,
            'display': lambda v, k=key: (f'{v:.3f}' if k == 'cumulative-layout-shift' else fmt_ms(v)) if v is not None else '—',
        })
    return out, score


def build_ai_bundle(findings, collect, probe, crux, metrics_rows):
    counts = {}
    for f in findings:
        counts[f['status']] = counts.get(f['status'], 0) + 1
    fails = [{
        'id': f['id'], 'domain': f['domain'], 'severity': f['severity'], 'metric': f['metric'],
        'data_source': f['data_source'], 'evidence': f['evidence'][:6], 'location': f['location'][:6],
    } for f in findings if f['status'] == 'fail']
    resources = sorted([a for a in probe.get('static_assets', [])], key=lambda x: x.get('bytes') or 0, reverse=True)[:8]
    return {
        'schema': 'wperf-ai-bundle-1.0',
        'url': collect.get('url'), 'final_url': collect.get('finalUrl'),
        'profile': collect.get('profile'), 'score': collect.get('score_summary'),
        'core_metrics': [{k: v for k, v in row.items() if k != 'display'} for row in metrics_rows],
        'counts': counts, 'failures': fails,
        'unknown_or_unable': [{'id': f['id'], 'reason': f['reason'], 'name': f['name']}
                              for f in findings if f['status'] in ('unknown', 'unable')],
        'run_warnings': collect.get('run_warnings', []),
        'crux': crux, 'control_site': probe.get('control_site'),
        'top_resources': [{'url': r['url'], 'type': r['type'], 'bytes': r.get('bytes'), 'compressed': r.get('compressed'),
                           'cache_control': r.get('cache_control')} for r in resources],
        'probe_summary': {
            'html_bytes': probe.get('html', {}).get('bytes'),
            'element_count': probe.get('html', {}).get('element_count'),
            'requests_sampled': len(probe.get('static_assets', [])),
            'blocking_scripts': sum(1 for s in probe.get('scripts', []) if s.get('blocking')),
            'third_party_hosts': sorted({urllib.parse.urlsplit(a['url']).hostname for a in probe.get('static_assets', []) if a.get('third_party') and urllib.parse.urlsplit(a['url']).hostname}),
            'fonts': {k: v for k, v in (probe.get('fonts') or {}).items() if k != 'faces'},
        },
        'task': '按 references/report-template.md 的 ai-analysis.json 契约写 ai-analysis.json；把 failures 聚合成少数根因簇，每簇给证据、根因、代码级处方、预期收益区间、验证方式与保护范围；不得编造 bundle 中不存在的证据。',
    }


# ---------------- Minimal Markdown -> HTML ----------------

def md_inline(s):
    s = html.escape(str(s))
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2" rel="noopener">\1</a>', s)
    return s


def md_to_html(md):
    lines = md.split('\n')
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```'):
            buf = []
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                buf.append(lines[i]); i += 1
            out.append('<pre><code>' + html.escape('\n'.join(buf)) + '</code></pre>')
            i += 1
            continue
        m = re.match(r'^(#{1,4})\s+(.*)$', line)
        if m:
            lvl = len(m.group(1))
            out.append(f'<h{lvl}>{md_inline(m.group(2))}</h{lvl}>')
            i += 1; continue
        if line.strip().startswith('|') and i + 1 < len(lines) and re.match(r'^\s*\|[\s:|-]+\|\s*$', lines[i + 1]):
            headers = [c.strip() for c in line.strip().strip('|').split('|')]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            out.append('<div class="table-wrap"><table><thead><tr>' + ''.join(f'<th>{md_inline(h)}</th>' for h in headers) + '</tr></thead><tbody>')
            for r in rows:
                out.append('<tr>' + ''.join(f'<td>{md_inline(c)}</td>' for c in r) + '</tr>')
            out.append('</tbody></table></div>')
            continue
        if re.match(r'^\s*[-*]\s+', line):
            buf = []
            while i < len(lines) and re.match(r'^\s*[-*]\s+', lines[i]):
                buf.append('<li>' + md_inline(re.sub(r'^\s*[-*]\s+', '', lines[i])) + '</li>'); i += 1
            out.append('<ul>' + ''.join(buf) + '</ul>')
            continue
        if not line.strip():
            i += 1; continue
        out.append('<p>' + md_inline(line) + '</p>')
        i += 1
    return '\n'.join(out)


def render_markdown(findings, collect, probe, crux, ai_analysis):
    rows, score = core_metric_rows(collect, crux)
    profile = collect.get('profile') or {}
    counts = {}
    for f in findings:
        counts[f['status']] = counts.get(f['status'], 0) + 1
    host = urllib.parse.urlsplit(collect.get('finalUrl') or collect.get('url') or '').hostname or 'site'
    lines = [f'# Web 性能体检报告 · {host}', '', f'生成时间：{time.strftime("%Y-%m-%d %H:%M", time.localtime())} · 规则版本：`wperf-1.0.0`', '']

    lines += ['## 一、结论先行', '']
    if ai_analysis and ai_analysis.get('executive_summary'):
        lines += [ai_analysis['executive_summary'], '']
    else:
        fails = [f for f in findings if f['status'] == 'fail']
        lines += [f'本次按 **{profile.get("targetDescription", "本地实验室口径")}** 完成 {profile.get("runs", 1)} 轮冷缓存采样，'
                  f'Lighthouse 性能分 p50 = **{round(score*100) if score is not None else "—"}**，'
                  f'共触发 **{len(fails)}** 项 WPERF-* 问题（pass {counts.get("pass", 0)} / unknown {counts.get("unknown", 0)} / na {counts.get("na", 0)}）。', '']
    tops = (ai_analysis or {}).get('top_bottlenecks') or []
    if tops:
        lines += ['### 核心瓶颈 Top 3', '']
        for idx, t in enumerate(tops[:3], 1):
            lines.append(f'{idx}. **{t.get("title")}** — {t.get("impact", "")}；{t.get("gain", "")}（涉及 {", ".join(t.get("rule_ids", []))}）')
        lines.append('')
    weekly = (ai_analysis or {}).get('weekly_three') or []
    if weekly:
        lines += ['### 本周先做的三件事', '']
        for idx, w in enumerate(weekly[:3], 1):
            lines.append(f'{idx}. {w}')
        lines.append('')

    crux = crux or {}
    ctrl = probe.get('control_site') or {}
    ctrl_text = (f'{ctrl.get("url")} · 响应 {fmt_ms(ctrl.get("response_time_ms"))}'
                 if ctrl.get('response_time_ms') is not None else
                 (f'{ctrl.get("url", "未测")} · 未成功（{short(ctrl.get("error", "未测"), 80)}）' if ctrl else '未测'))
    lines += ['### 口径声明', '',
              f'- **实验室**：{profile.get("targetDescription", "")}；冷缓存 {profile.get("runs", 1)} 轮，指标取 p50/p75；Lighthouse {profile.get("lighthouseVersion", "")}。',
              f'- **真实用户**：{"CrUX " + str(crux.get("source")) + " 已接入" if crux.get("available") else "无 CrUX 数据（未提供 API Key 或站点流量不足），本报告性能结论均为实验室推断，需真实用户数据验证"}。',
              f'- **对照站**：{ctrl_text}；用于排除测量机出口网络偏差。',
              '- **边界**：实验室指标为模拟估算，不等于真实设备实测；移动端结论不可外推至桌面端。', '']

    lines += ['## 二、体检概览', '', '| 指标 | 实验室 p50 | 实验室 p75 | 良好阈值 | 差阈值 | 实验室档位 | 真实用户 p75 |', '|---|---|---|---|---|---|---|']
    for r in rows:
        d = r['display']
        band = {'good': '良好', 'needs_improvement': '需改进', 'poor': '差', 'unknown': '无数据'}.get(r['lab_band'], r['lab_band'])
        lines.append(f'| {r["label"]} | {d(r["lab_p50"])} | {d(r["lab_p75"])} | ≤{d(r["good"])} | ≥{d(r["poor"])} | {band} | {d(r["field_p75"])} |')
    lines += ['', f'- **规则统计**：pass {counts.get("pass", 0)} / fail {counts.get("fail", 0)} / unknown {counts.get("unknown", 0)} / na {counts.get("na", 0)} / unable {counts.get("unable", 0)}（共 {len(findings)} 项）',
              f'- **资源画像**：HTML {fmt_bytes(probe.get("html", {}).get("bytes"))}，静态 DOM 元素 {probe.get("html", {}).get("element_count", "—")}，抽样静态资源 {len(probe.get("static_assets", []))} 个，阻塞脚本 {sum(1 for s in probe.get("scripts", []) if s.get("blocking"))} 个。',
              '']
    if collect.get('run_warnings'):
        lines += ['- **采集告警**：' + '；'.join(collect['run_warnings'][:4]), '']

    lines += ['## 三、根因簇与修复处方', '']
    clusters = (ai_analysis or {}).get('clusters') or []
    if clusters:
        for idx, c in enumerate(clusters, 1):
            lines += [f'### {idx}. {c.get("title")}', '',
                      f'**一句话结论**：{c.get("conclusion", "")}', '',
                      f'**涉及规则**：{", ".join(c.get("rule_ids", []))}', '',
                      '**证据**：']
            for e in c.get('evidence', [])[:6]:
                lines.append(f'- {e}')
            lines += ['', f'**根因**：{c.get("root_cause", "")}', '', '**修复处方**：', c.get('fix', ''), '',
                      f'**预期收益**：{c.get("gain", "需验证")}', '',
                      f'**验证方式**：{c.get("verify", "")}', '',
                      f'**保护名单**：{c.get("protection", "无")}', '']
    else:
        lines += ['> 待 AI 归因：先读取 `ai-bundle.json` 写 `ai-analysis.json`，再用 `--ai-analysis` 重跑 `analyze.py` 渲染最终处方。', '']

    lines += ['## 四、问题明细表（68 项规则）', '', '| 编号 | 规则 | 状态 | 严重程度 | 指标 | 证据 / 位置 | 数据来源 |', '|---|---|---|---|---|---|---|']
    for f in findings:
        ev = '；'.join(f['evidence'][:2]) if f['evidence'] else (f['reason'] or '—')
        if f['location']: ev += ' · 位置: ' + ', '.join(short(x, 60) for x in f['location'][:2])
        lines.append(f'| {f["id"]} | {f["name"]} | {f["status"]} | {f["severity"]} | {f["metric"]} | {short(ev.replace("|", "｜"), 240)} | {f["data_source"]} |')
    lines.append('')

    lines += ['## 五、优先级与排期', '']
    for prio, sevs, label in [('P0', ['Blocker'], '立即阻断处理'), ('P1', ['Critical', 'High'], '本迭代优先'), ('P2', ['Medium', 'Low'], '排期优化')]:
        items = [f for f in findings if f['status'] == 'fail' and f['severity'] in sevs]
        lines += [f'### {prio} · {label}（{len(items)} 项）', '']
        for f in items[:20]:
            lines.append(f'- `[{f["severity"]}]` **{f["id"]} · {f["name"]}** · 指标 {f["metric"]} · 预期收益 {f["gain"]} · 验证：{f["verify"]}')
        if not items: lines.append('- 无')
        lines.append('')

    lines += ['## 六、待确认项与边界', '']
    unk = [f for f in findings if f['status'] in ('unknown', 'unable')]
    for f in unk:
        lines.append(f'- **{f["id"]} · {f["name"]}**（{f["status"]}）：{f["reason"] or "需人工确认"}')
    if not unk: lines.append('- 无')
    notes = (ai_analysis or {}).get('boundary_notes') or []
    for n in notes: lines.append(f'- {n}')
    lines += ['', '## 七、复检与棘轮', '',
              f'- 基线：实验室 p75（LCP {rows[0]["display"](rows[0]["lab_p75"])} / TBT {rows[2]["display"](rows[2]["lab_p75"])} / CLS {rows[3]["lab_p75"]}）。',
              '- 优化后使用**同一口径**重跑 `collect.mjs` 与 `probe.py`，再运行 `compare.py` 输出 diff 与回归门禁。',
              '- 核心指标回退视为棘轮触发，需回退或解释；视觉、交互、SEO 字段与第三方统计设护栏。', '']
    return '\n'.join(lines)


def render_checklist(findings):
    lines = ['# 性能整改清单', '', '按 P0 → P2 与影响 × 成本排序；改前先列保护名单，优先做加法。', '']
    for prio, sevs in [('P0', ['Blocker']), ('P1', ['Critical', 'High']), ('P2', ['Medium', 'Low'])]:
        items = [f for f in findings if f['status'] == 'fail' and f['severity'] in sevs]
        lines.append(f'## {prio}（{len(items)} 项）')
        for f in items:
            lines.append(f'- [ ] [{prio} / {f["severity"]}] {f["id"]} · {f["name"]} · 指标 {f["metric"]} · 预期收益 {f["gain"]} · 验证：{f["verify"]} · 数据来源：{f["data_source"]}')
        lines.append('')
    return '\n'.join(lines)


def write_html(md, out_path, title):
    with open(TPL_PATH, encoding='utf-8') as f:
        tpl = f.read()
    body = md_to_html(md)
    out = tpl.replace('{{TITLE}}', html.escape(title)).replace('{{GENERATED_AT}}', time.strftime('%Y-%m-%d %H:%M')).replace('{{CONTENT}}', body)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--collect')
    ap.add_argument('--probe')
    ap.add_argument('--crux', help='optional crux.json (else taken from probe.json)')
    ap.add_argument('--findings', help='pass 2: existing findings.json')
    ap.add_argument('--ai-analysis', help='pass 2: AI-produced ai-analysis.json')
    ap.add_argument('--checks', default=CHECKS_PATH)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    if args.findings:
        raw = load_json(args.findings)
        findings = raw['findings'] if isinstance(raw, dict) and 'findings' in raw else raw
        collect = load_json(args.collect) if args.collect else {}
        probe = load_json(args.probe) if args.probe else {}
        crux = load_json(args.crux) if args.crux else probe.get('crux') or {}
        ai = load_json(args.ai_analysis) if args.ai_analysis else None
    else:
        if not (args.collect and args.probe):
            ap.error('pass 1 requires --collect and --probe')
        collect = load_json(args.collect)
        probe = load_json(args.probe)
        crux = load_json(args.crux) if args.crux else probe.get('crux') or {}
        checks = load_json(args.checks)
        ctx = build_context(collect, probe, crux, collect['runs'][0]['lhr'])
        findings = evaluate_rules(checks, ctx)
        with open(os.path.join(args.out_dir, 'findings.json'), 'w', encoding='utf-8') as f:
            json.dump({'schema': 'wperf-findings-1.0', 'url': collect.get('url'), 'collected_at': collect.get('collectedAt'),
                       'profile': collect.get('profile'), 'findings': findings}, f, ensure_ascii=False, indent=2)
        rows, _ = core_metric_rows(collect, crux)
        bundle = build_ai_bundle(findings, collect, probe, crux, rows)
        with open(os.path.join(args.out_dir, 'ai-bundle.json'), 'w', encoding='utf-8') as f:
            json.dump(bundle, f, ensure_ascii=False, indent=2)
        counts = {}
        for f in findings: counts[f['status']] = counts.get(f['status'], 0) + 1
        print('findings:', counts, '->', os.path.join(args.out_dir, 'findings.json'))
        print('ai bundle ->', os.path.join(args.out_dir, 'ai-bundle.json'))
        return

    md = render_markdown(findings, collect, probe, crux, ai)
    md_path = os.path.join(args.out_dir, '体检报告.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)
    cl_path = os.path.join(args.out_dir, '整改清单.md')
    with open(cl_path, 'w', encoding='utf-8') as f:
        f.write(render_checklist(findings))
    host = urllib.parse.urlsplit(collect.get('finalUrl') or collect.get('url') or '').hostname or 'site'
    write_html(md, os.path.join(args.out_dir, '体检报告.html'), f'Web 性能体检报告 · {host}')
    print('reports ->', md_path, cl_path, os.path.join(args.out_dir, '体检报告.html'))


if __name__ == '__main__':
    main()
