#!/usr/bin/env python3
"""Compare two WPERF findings/reports and enforce a ratchet gate on core metrics."""

import argparse
import json
import os
import time
import urllib.parse

METRICS = [
    ('largest-contentful-paint', 'LCP'),
    ('first-contentful-paint', 'FCP'),
    ('total-blocking-time', 'TBT'),
    ('cumulative-layout-shift', 'CLS'),
    ('server-response-time', 'TTFB'),
    ('speed-index', 'Speed Index'),
]


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def fmt(v, key):
    if v is None: return '—'
    return f'{v:.3f}' if key == 'cumulative-layout-shift' else (f'{v:.0f} ms' if v < 1000 else f'{v/1000:.2f} s')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--before', required=True, help='before findings.json')
    ap.add_argument('--after', required=True, help='after findings.json')
    ap.add_argument('--before-collect')
    ap.add_argument('--after-collect')
    ap.add_argument('--out', required=True, help='diff.md')
    ap.add_argument('--ratchet-out', help='ratchet.json')
    ap.add_argument('--tolerance', type=float, default=0.05, help='allowed regression ratio (default 0.05 = 5%%)')
    ap.add_argument('--noise-floor-ms', type=float, default=50.0, help='absolute noise floor for ms metrics (default 50ms)')
    ap.add_argument('--cls-abs', type=float, default=0.01, help='absolute CLS regression threshold (default 0.01)')
    ap.add_argument('--strict', action='store_true', help='exit 1 if any core metric regresses beyond tolerance')
    args = ap.parse_args()

    before, after = load(args.before), load(args.after)
    bf = {f['id']: f for f in before.get('findings', [])}
    af = {f['id']: f for f in after.get('findings', [])}
    bc = load(args.before_collect) if args.before_collect else {}
    ac = load(args.after_collect) if args.after_collect else {}

    bp, ap_ = bc.get('profile') or before.get('profile') or {}, ac.get('profile') or after.get('profile') or {}
    same_profile = (bp.get('formFactor') == ap_.get('formFactor') and bp.get('runs') == ap_.get('runs')
                    and bp.get('throttlingMethod') == ap_.get('throttlingMethod'))
    same_url = before.get('url') == after.get('url')

    lines = [f'# 性能复检对比 · {urllib.parse.urlsplit(after.get("url") or "").hostname or "site"}', '',
             f'生成时间：{time.strftime("%Y-%m-%d %H:%M")} · 口径一致：{"是" if same_profile and same_url else "否（不可作最终结论）"}', '']
    if not same_profile or not same_url:
        lines += ['> 警告：两次采集口径或目标 URL 不一致，以下数字仅作过程记录，不作最终结论。', '']

    lines += ['## 一、核心指标前后对比（实验室 p75）', '',
              '| 指标 | 优化前 p75 | 优化后 p75 | 变化 | 棘轮判定 |', '|---|---|---|---|---|']
    ratchet = {'schema': 'wperf-ratchet-1.0', 'url': after.get('url'), 'same_profile': same_profile and same_url,
               'checked_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'metrics': {}, 'regressions': []}
    for key, label in METRICS:
        b = (bc.get('metrics_summary') or {}).get(key, {}).get('p75')
        a = (ac.get('metrics_summary') or {}).get(key, {}).get('p75')
        if b is None or a is None:
            delta, verdict = '—', '无数据'
        else:
            diff = a - b
            noise = args.cls_abs if key == 'cumulative-layout-shift' else args.noise_floor_ms
            ratio = abs(diff) / b if b else 0
            # Both relative tolerance and an absolute noise floor must be exceeded,
            # so tiny values like TTFB 1ms -> 2.5ms do not trigger false regressions.
            improved = diff < 0 and abs(diff) > noise and (b == 0 or ratio > args.tolerance)
            regressed = diff > 0 and diff > noise and (b == 0 or ratio > args.tolerance)
            verdict = '改善' if improved else ('回退' if regressed else '持平')
            delta = f'{diff:+.3f}' if key == 'cumulative-layout-shift' else f'{diff:+.0f} ms' if abs(diff) < 1000 else f'{diff/1000:+.2f} s'
            ratchet['metrics'][key] = {'before': b, 'after': a, 'delta': round(diff, 3), 'verdict': verdict}
            if regressed: ratchet['regressions'].append(key)
        lines.append(f'| {label} | {fmt(b, key)} | {fmt(a, key)} | {delta} | {verdict} |')

    fixed = [f for fid, f in bf.items() if f['status'] == 'fail' and af.get(fid, {}).get('status') == 'pass']
    introduced = [f for fid, f in af.items() if f['status'] == 'fail' and bf.get(fid, {}).get('status') != 'fail']
    remaining = [f for fid, f in af.items() if f['status'] == 'fail' and bf.get(fid, {}).get('status') == 'fail']
    lines += ['', '## 二、问题消长', '', f'- 已修复：{len(fixed)} 项 · 新增：{len(introduced)} 项 · 仍存在：{len(remaining)} 项', '']
    for title, arr in [('已修复', fixed), ('新增', introduced), ('仍存在', remaining)]:
        lines += [f'### {title}（{len(arr)}）', '']
        for f in arr[:30]:
            lines.append(f'- {f["id"]} · {f["name"]} · [{f["severity"]}] · {f["metric"]}')
        if not arr: lines.append('- 无')
        lines.append('')

    lines += ['## 三、棘轮门禁与下一步', '',
              f'- 回退项：{", ".join(ratchet["regressions"]) if ratchet["regressions"] else "无"}（容差 {args.tolerance*100:.0f}%）',
              '- 若核心指标回退，先回退对应改动或解释测量噪声；确认无回退后再把本次 p75 记为新上限。',
              '- 视觉、交互、SEO 字段与第三方统计的护栏需同时通过。', '']
    if ratchet['regressions'] and not same_profile:
        lines += ['> 注意：口径不一致时的「回退」可能是测量条件差异，请同口径复测后再判定。', '']

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    ratchet_path = args.ratchet_out or os.path.join(os.path.dirname(os.path.abspath(args.out)), 'ratchet.json')
    with open(ratchet_path, 'w', encoding='utf-8') as f:
        json.dump(ratchet, f, ensure_ascii=False, indent=2)
    print(f'diff -> {os.path.abspath(args.out)}; regressions={ratchet["regressions"]}')
    if args.strict and ratchet['regressions']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
