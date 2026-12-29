#!/usr/bin/env python3
"""Lightweight HTTP/DOM probe for web performance audits.

GET only, SSRF guard by default, timeout + politeness limits, no credentials stored.
Optional --crux uses PSI_API_KEY from environment to fetch CrUX p75 field data.
"""

import argparse
import gzip
import io
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from html.parser import HTMLParser
from ipaddress import ip_address, ip_network

PRIVATE_NETS = [
    ip_network('0.0.0.0/8'), ip_network('10.0.0.0/8'), ip_network('127.0.0.0/8'),
    ip_network('169.254.0.0/16'), ip_network('172.16.0.0/12'), ip_network('192.168.0.0/16'),
    ip_network('100.64.0.0/10'), ip_network('::1/128'), ip_network('fc00::/7'),
    ip_network('fe80::/10'),
]
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'


def host_is_private(host):
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return True
    for info in infos:
        ip = ip_address(info[4][0])
        if any(ip in net for net in PRIVATE_NETS):
            return True
    return False


def normalize_url(raw):
    if not re.match(r'^https?://', raw, re.I):
        raw = 'https://' + raw
    p = urllib.parse.urlsplit(raw)
    if not p.hostname:
        raise ValueError('invalid URL')
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc, p.path or '/', p.query, ''))


def decode_body(body, encoding):
    enc = (encoding or '').lower()
    try:
        if 'gzip' in enc:
            return gzip.GzipFile(fileobj=io.BytesIO(body)).read()
        if 'deflate' in enc:
            try:
                return zlib.decompress(body)
            except zlib.error:
                return zlib.decompress(body, -zlib.MAX_WBITS)
    except Exception:
        return body
    return body


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.scripts = []
        self.stylesheets = []
        self.hints = {'preload': [], 'preconnect': [], 'dns_prefetch': [], 'prefetch': [], 'modulepreload': []}
        self.images = []
        self.sources = []
        self.inline_styles = []
        self.inline_script_bytes = 0
        self.inline_script_samples = []
        self._in_script = False
        self._in_style = False
        self._buf = []
        self.element_count = 0
        self.max_depth = 0
        self._depth = 0
        self.viewport = False
        self.empty_src_href = 0
        self.iframe_count = 0
        self.table_count = 0
        self.title = ''
        self.in_head = False

    def handle_starttag(self, tag, attrs):
        if tag == 'head': self.in_head = True
        if tag == 'body': self.in_head = False
        self.element_count += 1
        self._depth += 1
        self.max_depth = max(self.max_depth, self._depth)
        a = dict(attrs)
        src = a.get('src') or ''
        href = a.get('href') or ''
        if ('src' in a and src == '') or (tag in ('a', 'link', 'area', 'base') and 'href' in a and href == ''):
            self.empty_src_href += 1
        if tag == 'html' and a.get('lang'):
            pass
        if tag == 'meta' and (a.get('name') or '').lower() == 'viewport':
            self.viewport = True
        if tag == 'iframe':
            self.iframe_count += 1
        if tag == 'table':
            self.table_count += 1
        if tag == 'script':
            if src:
                self.scripts.append({
                    'src': src, 'async': 'async' in a, 'defer': 'defer' in a,
                    'type': a.get('type', ''), 'nomodule': 'nomodule' in a,
                    'in_head': self.in_head,
                })
            else:
                self._in_script = True
                self._buf = []
        elif tag == 'link':
            rel = (a.get('rel') or '').lower().split()
            if 'stylesheet' in rel:
                self.stylesheets.append({'href': href, 'media': a.get('media', 'all')})
            for key in ('preload', 'preconnect', 'dns-prefetch', 'prefetch', 'modulepreload'):
                if key in rel:
                    self.hints[key].append({
                        'href': href, 'as': a.get('as'), 'fetchpriority': a.get('fetchpriority'),
                        'crossorigin': 'crossorigin' in a,
                    })
            if 'icon' in rel and href:
                self.hints.setdefault('icon', []).append({'href': href})
        elif tag == 'img':
            self.images.append({
                'src': src, 'width': a.get('width'), 'height': a.get('height'),
                'loading': a.get('loading'), 'srcset': a.get('srcset'), 'sizes': a.get('sizes'),
                'fetchpriority': a.get('fetchpriority'),
            })
        elif tag == 'source':
            self.sources.append({'type': a.get('type'), 'srcset': a.get('srcset'), 'media': a.get('media')})
        elif tag == 'style':
            self._in_style = True
            self._buf = []

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and (tag == 'script' and self._in_script or tag == 'style' and self._in_style):
            text = ''.join(self._buf)
            if tag == 'script':
                self.inline_script_bytes += len(text.encode('utf-8', 'ignore'))
                if len(text) > 120:
                    self.inline_script_samples.append(text[:400])
                self._in_script = False
            else:
                self.inline_styles.append(text[:200000])
                self._in_style = False
            self._buf = []
        if tag not in ('img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'area', 'base', 'col', 'embed', 'param', 'track', 'wbr'):
            self._depth = max(0, self._depth - 1)

    def handle_data(self, data):
        if self._in_script or self._in_style:
            self._buf.append(data)


FONT_FACE_RE = re.compile(r'@font-face\s*\{([^}]*)\}', re.I)
CSS_COMMENT_RE = re.compile(r'/\*.*?\*/', re.S)


def parse_fonts(css_texts, base_url, page_host):
    faces = []
    for css in css_texts:
        clean = CSS_COMMENT_RE.sub('', css)
        for block in FONT_FACE_RE.findall(clean):
            fam = re.search(r'font-family\s*:\s*([^;]+)', block, re.I)
            disp = re.search(r'font-display\s*:\s*([^;]+)', block, re.I)
            src = re.search(r'src\s*:\s*([^;]+)', block, re.I)
            ur = re.search(r'unicode-range\s*:\s*([^;]+)', block, re.I)
            sa = re.search(r'size-adjust\s*:\s*([^;]+)', block, re.I)
            src_str = src.group(1) if src else ''
            formats = re.findall(r'format\s*\(\s*["\']?([^"\')]+)', src_str, re.I)
            urls = re.findall(r'url\s*\(\s*["\']?([^"\')]+)', src_str, re.I)
            face_urls = [urllib.parse.urljoin(base_url, u) for u in urls]
            faces.append({
                'family': fam.group(1).strip().strip('"\'') if fam else None,
                'font_display': disp.group(1).strip() if disp else None,
                'formats': [f.lower() for f in formats],
                'unicode_range': ur.group(1).strip() if ur else None,
                'size_adjust': sa.group(1).strip() if sa else None,
                'urls': face_urls,
                'third_party': any(urllib.parse.urlsplit(u).hostname != page_host for u in face_urls),
            })
    families = sorted({f['family'] for f in faces if f['family']})
    return {
        'faces': faces,
        'families': families,
        'family_count': len(families),
        'weight_count': len({f['family'] for f in faces}),
        'has_woff2': any('woff2' in f['formats'] for f in faces),
        'all_have_font_display': bool(faces) and all(f['font_display'] for f in faces),
        'has_unicode_range': any(f['unicode_range'] for f in faces),
        'has_size_adjust': any(f['size_adjust'] for f in faces),
        'third_party_hosts': sorted({urllib.parse.urlsplit(u).hostname for f in faces for u in f['urls']
                                     if urllib.parse.urlsplit(u).hostname and urllib.parse.urlsplit(u).hostname != page_host}),
    }


def fetch(url, allow_private, timeout, max_bytes=3_000_000):
    host = urllib.parse.urlsplit(url).hostname
    if not allow_private and host_is_private(host):
        raise PermissionError(f'refusing private/loopback address: {host} (use --allow-private for local test pages)')
    opener = urllib.request.build_opener(NoRedirect())
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,stylesheet,*/*;q=0.8',
        'Accept-Encoding': 'gzip, deflate',
    })
    t0 = time.perf_counter()
    with opener.open(req, timeout=timeout) as resp:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        headers = {k.lower(): v for k, v in resp.headers.items()}
        body = resp.read(max_bytes)
        body = decode_body(body, headers.get('content-encoding'))
        return {
            'status': resp.status,
            'headers': headers,
            'body': body,
            'elapsed_ms': elapsed_ms,
            'content_length': len(body),
        }


def fetch_with_redirects(url, allow_private, timeout, max_hops=6):
    chain = []
    current = url
    for _ in range(max_hops):
        try:
            r = fetch(current, allow_private, timeout)
        except urllib.error.HTTPError as e:
            headers = {k.lower(): v for k, v in e.headers.items()}
            r = {'status': e.code, 'headers': headers, 'body': b'', 'elapsed_ms': 0, 'content_length': 0}
        if r['status'] in (301, 302, 303, 307, 308) and r['headers'].get('location'):
            loc = urllib.parse.urljoin(current, r['headers']['location'])
            chain.append({'status': r['status'], 'url': current, 'location': loc})
            current = loc
            continue
        return current, chain, r
    raise RuntimeError('too many redirects')


def asset_type(ext):
    ext = ext.lower()
    if ext in ('.js', '.mjs'): return 'script'
    if ext == '.css': return 'stylesheet'
    if ext in ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.avif', '.svg'): return 'image'
    if ext in ('.woff', '.woff2', '.ttf', '.otf', '.eot'): return 'font'
    if ext in ('.ico',): return 'icon'
    return 'other'


def is_third_party(url, host):
    h = urllib.parse.urlsplit(url).hostname
    return bool(h and h != host)


def probe_site(url, allow_private, timeout, max_requests):
    final_url, chain, resp = fetch_with_redirects(url, allow_private, timeout)
    page_host = urllib.parse.urlsplit(final_url).hostname
    html_bytes = resp['body']
    text = html_bytes.decode('utf-8', 'replace')
    parser = PageParser()
    try:
        parser.feed(text)
    except Exception as e:
        print(f'html parse warning: {e}', file=sys.stderr)
    headers = resp['headers']
    cc = headers.get('cache-control', '')
    result = {
        'schema': 'wperf-probe-1.0',
        'url': url,
        'final_url': final_url,
        'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'errors': [],
        'redirect_chain': chain,
        'http': {
            'status': resp['status'],
            'content_type': headers.get('content-type'),
            'content_encoding': headers.get('content-encoding'),
            'compressed': 'gzip' in (headers.get('content-encoding') or '').lower()
                          or 'br' in (headers.get('content-encoding') or '').lower(),
            'cache_control': cc,
            'immutable': 'immutable' in cc.lower() or ('max-age=' in cc.lower() and 'no-cache' not in cc.lower()),
            'etag': headers.get('etag'),
            'set_cookie': bool(headers.get('set-cookie')),
            'server': headers.get('server'),
            'cdn_hint': headers.get('server') or headers.get('x-cache') or headers.get('cf-ray') or headers.get('x-powered-by'),
            'response_time_ms': resp['elapsed_ms'],
            'transfer_size': len(html_bytes),
        },
        'html': {
            'bytes': len(html_bytes),
            'element_count': parser.element_count,
            'max_depth': parser.max_depth,
            'viewport': parser.viewport,
            'empty_src_href': parser.empty_src_href,
            'iframe_count': parser.iframe_count,
            'table_count': parser.table_count,
            'title': parser.title,
        },
        'scripts': [],
        'stylesheets': parser.stylesheets,
        'hints': parser.hints,
        'images': [],
        'inline_script_bytes': parser.inline_script_bytes,
        'inline_script_samples': parser.inline_script_samples,
        'fonts': {},
        'static_assets': [],
        'request_budget': max_requests,
    }

    for s in parser.scripts:
        u = urllib.parse.urljoin(final_url, s['src'])
        s['absolute_url'] = u
        s['third_party'] = is_third_party(u, page_host)
        s['blocking'] = not (s['async'] or s['defer'] or s['type'] == 'module' or s['nomodule'])
        result['scripts'].append(s)

    for img in parser.images:
        u = urllib.parse.urljoin(final_url, img['src']) if img['src'] else ''
        img['absolute_url'] = u
        img['ext'] = os.path.splitext(urllib.parse.urlsplit(u).path)[1]
        img['third_party'] = is_third_party(u, page_host)
        img['sized'] = bool(img['width'] and img['height'])
        img['lazy'] = (img['loading'] or '').lower() == 'lazy'
        result['images'].append(img)

    css_texts = list(parser.inline_styles)
    budget = max_requests - 1
    sampled = []
    candidates = []
    for st in result['stylesheets']:
        u = urllib.parse.urljoin(final_url, st['href'])
        if not u.startswith('http'): continue
        candidates.append(('stylesheet', u))
    for sc in result['scripts']:
        if sc['absolute_url'].startswith('http'):
            candidates.append(('script', sc['absolute_url']))
    for img in result['images'][:6]:
        if img['absolute_url'].startswith('http'):
            candidates.append(('image', img['absolute_url']))
    font_urls = []
    for f in result['fonts'].get('faces', []):
        font_urls.extend(f['urls'])
    for u in font_urls[:3]:
        candidates.append(('font', u))

    for typ, u in candidates:
        if budget <= 0: break
        ext = os.path.splitext(urllib.parse.urlsplit(u).path)[1]
        typ = asset_type(ext) if ext else typ
        budget -= 1
        try:
            r = fetch(u, allow_private, timeout)
            h = r['headers']
            cc = h.get('cache-control', '')
            entry = {
                'url': u, 'type': typ, 'status': r['status'],
                'content_type': h.get('content-type'),
                'content_encoding': h.get('content-encoding'),
                'compressed': 'gzip' in (h.get('content-encoding') or '').lower()
                              or 'br' in (h.get('content-encoding') or '').lower(),
                'cache_control': cc,
                'immutable': 'immutable' in cc.lower() or ('max-age=' in cc.lower() and 'no-cache' not in cc.lower()),
                'etag': h.get('etag'),
                'set_cookie': bool(h.get('set-cookie')),
                'bytes': r['content_length'],
                'third_party': is_third_party(u, page_host),
            }
            sampled.append(entry)
            if typ == 'stylesheet':
                css_texts.append(r['body'].decode('utf-8', 'replace'))
                entry['text_bytes'] = r['content_length']
            if typ == 'image':
                for img in result['images']:
                    if img['absolute_url'] == u:
                        img['bytes'] = r['content_length']
        except Exception as e:
            result['errors'].append(f'asset fetch failed {u}: {type(e).__name__}: {str(e)[:120]}')
            time.sleep(0.2)

    result['static_assets'] = sampled
    result['fonts'] = parse_fonts(css_texts, final_url, page_host)
    return result


def fetch_crux(url, api_key, form_factor):
    if not api_key:
        return {'available': False, 'reason': 'no_api_key', 'note': '未提供 PSI_API_KEY，未采集真实用户数据'}
    strategy = 'DESKTOP' if form_factor == 'desktop' else 'PHONE'
    out = {'available': False, 'source': None, 'metrics': {}, 'note': ''}
    # Prefer dedicated CrUX API (PSI v5 plans to stop returning CrUX data).
    try:
        body = json.dumps({'url': url, 'formFactor': strategy}).encode('utf-8')
        req = urllib.request.Request(
            f'https://chromeuxreport.googleapis.com/v1.8:runQuery?key={urllib.parse.quote(api_key)}',
            data=body, headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        metrics = data.get('record', {}).get('metrics', {})
        if metrics:
            out['available'] = True
            out['source'] = 'CrUX API v1.8'
            for k, v in metrics.items():
                out['metrics'][k] = {'p75': v.get('percentiles', {}).get('median')}
            return out
        out['note'] = 'CrUX API 返回空记录（站点流量不足或未收录）'
    except Exception as e:
        out['note'] = f'CrUX API 失败: {type(e).__name__}: {str(e)[:120]}'

    # Fallback: PSI v5 loadingExperience
    try:
        psi_url = ('https://www.googleapis.com/pagespeedonline/v5/runPagespeed?'
                   f'url={urllib.parse.quote(url, safe="")}&strategy={strategy.lower()}'
                   f'&key={urllib.parse.quote(api_key)}')
        with urllib.request.urlopen(psi_url, timeout=40) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        le = data.get('loadingExperience', {}).get('metrics', {})
        if le:
            out['available'] = True
            out['source'] = 'PSI v5 loadingExperience'
            for k, v in le.items():
                out['metrics'][k] = {'p75': v.get('percentile'), 'category': v.get('category')}
            out['note'] = 'PSI 真实用户数据（官方计划后续停止在 PSI 中返回 CrUX，建议改用 CrUX API）'
            return out
    except Exception as e:
        out['note'] += f'; PSI fallback 失败: {type(e).__name__}: {str(e)[:120]}'
    return out


def main():
    ap = argparse.ArgumentParser(description='Web performance HTTP/DOM probe')
    ap.add_argument('--url', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--allow-private', action='store_true', help='allow localhost/private targets (local test pages only)')
    ap.add_argument('--timeout', type=float, default=12.0)
    ap.add_argument('--max-requests', type=int, default=10)
    ap.add_argument('--crux', action='store_true', help='include CrUX field data (requires PSI_API_KEY env)')
    ap.add_argument('--control-url', help='measure a control site on the same link to detect local proxy/network bias')
    ap.add_argument('--form-factor', choices=['mobile', 'desktop'], default='mobile')
    args = ap.parse_args()

    url = normalize_url(args.url)
    data = probe_site(url, args.allow_private, args.timeout, args.max_requests)
    if args.crux:
        data['crux'] = fetch_crux(url, os.environ.get('PSI_API_KEY'), args.form_factor)
    if args.control_url:
        try:
            cu = normalize_url(args.control_url)
            cr = fetch(cu, args.allow_private, args.timeout)
            data['control_site'] = {'url': cu, 'status': cr['status'], 'response_time_ms': cr['elapsed_ms']}
        except Exception as e:
            data['control_site'] = {'url': args.control_url, 'error': f'{type(e).__name__}: {str(e)[:120]}'}

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f'probe -> {os.path.abspath(args.out)} (assets={len(data["static_assets"])}, errors={len(data["errors"])})')


if __name__ == '__main__':
    main()
