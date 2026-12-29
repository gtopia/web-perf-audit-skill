#!/usr/bin/env python3
"""生成两个本地测试站点样例：劣化站(slow-site) 与优化站(fast-site)。

用于离线验证 run_audit.py / analyze.py / compare.py 的 pass/fail 判定与复检 diff，
不联网、不触碰线上站点，也不向仓库提交大体积二进制资源。
"""

import argparse
import os
import random
import struct
import zlib
from pathlib import Path


def png(path: Path, w: int, h: int, color=None, noise=False):
    rnd = random.Random(7)
    if noise:
        rows = [b'\x00' + bytes(rnd.randrange(256) for _ in range(w * 3)) for _ in range(h)]
        level = 6
    else:
        rows = [b'\x00' + bytes(color) * w for _ in range(h)]
        level = 9
    raw = b''.join(rows)

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    path.write_bytes(
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw, level))
        + chunk(b'IEND', b'')
    )


def make_slow(root: Path):
    assets = root / 'assets'
    assets.mkdir(parents=True, exist_ok=True)
    png(assets / 'hero.png', 1400, 900, noise=True)
    png(assets / 'below.png', 800, 400, (80, 140, 200))

    css = "@font-face { font-family: 'DemoSans'; src: url('/assets/demo.ttf') format('truetype'); }\n"
    css += '\n'.join(f'.c{i} {{ color: rgb({i%255},{i%128},{i%64}); padding: {i%8}px; }}' for i in range(1800))
    (assets / 'blocking.css').write_text(css + '\n', encoding='utf-8')

    js = 'window.__n = 0;\n' + '\n'.join(f'function f{i}(){{ return {i} * 2 + window.__n; }}' for i in range(4000))
    (assets / 'blocking.js').write_text(js + '\n', encoding='utf-8')
    (assets / 'demo.ttf').write_bytes(b'\x00\x01\x00\x00' + b'F' * 180000)

    (root / 'index.html').write_text('''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>性能体检劣化样例页</title>
<link rel="stylesheet" href="/assets/blocking.css">
<script src="/assets/blocking.js"></script>
</head>
<body>
<h1 style="font-family:'DemoSans',sans-serif">性能体检样例页</h1>
<p id="intro" style="font-family:'DemoSans',sans-serif">这是一个用于验证体检流水线的本地劣化测试页面。</p>
<img class="c1" src="/assets/below.png" loading="lazy">
<img src="/assets/hero.png">
<img src="/assets/below.png" loading="lazy">
<div id="target"></div>
<script>
var start = performance.now();
while (performance.now() - start < 260) {}
for (var i = 0; i < 40; i++) {
  setTimeout(function () {
    var el = document.createElement('span');
    el.textContent = 'block ' + i;
    document.getElementById('target').appendChild(el);
  }, 300 + i * 10);
}
</script>
</body>
</html>
''', encoding='utf-8')


def make_fast(root: Path):
    assets = root / 'assets'
    assets.mkdir(parents=True, exist_ok=True)
    png(assets / 'hero.png', 800, 514, (220, 120, 80))
    png(assets / 'below.png', 400, 200, (80, 140, 200))
    (assets / 'critical.css').write_text('body{font:16px system-ui;margin:24px}img{max-width:100%}\n', encoding='utf-8')
    (assets / 'app.js').write_text('window.__ready=true;\n', encoding='utf-8')
    (root / 'index.html').write_text('''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>性能体检优化后样例页</title>
<link rel="preload" as="image" fetchpriority="high" href="/assets/hero.png">
<link rel="stylesheet" href="/assets/critical.css">
<script src="/assets/app.js" defer></script>
</head>
<body>
<h1>性能体检样例页（优化后）</h1>
<img src="/assets/hero.png" width="800" height="514" fetchpriority="high" alt="主图">
<img src="/assets/below.png" width="400" height="200" loading="lazy" alt="次图">
</body>
</html>
''', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description='Generate local WPERF audit fixtures')
    ap.add_argument('--out', default='/tmp/wperf-fixtures', help='output directory')
    args = ap.parse_args()
    out = Path(args.out).resolve()
    make_slow(out / 'slow-site')
    make_fast(out / 'fast-site')
    print(f'fixtures generated: {out / "slow-site"} , {out / "fast-site"}')


if __name__ == '__main__':
    main()
