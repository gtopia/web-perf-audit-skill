#!/usr/bin/env python3
"""机检 web-perf-audit-skill 的必备件、68 项完整性与公开信息 hygiene。

用法:
    python3 scripts/quality_check.py [skill目录]

每一项输出 ✓ / ! / ✗ 与原因；✗ 必须修。有 ✗ 时退出码为 1。
机检查的是「有没有」，不是「好不好」——好不好由 VERIFICATION.md 的出厂验证回答。
"""

import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

OK, WARN, BAD = '✓', '!', '✗'
ROOT = Path(__file__).resolve().parent.parent
DESC_SOFT, DESC_HARD = 300, 1024
LINES_SOFT, LINES_HARD = 350, 500
ABS_PATH = re.compile(r'(/Users/[^\s/`)]+/|/home/[^\s/`)]+/|\b[A-Za-z]:\\?[A-Za-z])')
SHIPPED_DOCS = ['SKILL.md', 'README.md', 'README_EN.md', 'CONTRIBUTING.md', 'VERIFICATION.md', 'CHANGELOG.md', 'LICENSE']


class Report:
    def __init__(self):
        self.rows = []

    def add(self, mark, name, msg, fix=''):
        self.rows.append((mark, name, msg, fix))

    def dump(self):
        for mark, name, msg, fix in self.rows:
            print(f'  {mark} {name}：{msg}')
            if fix and mark != OK:
                print('      → ' + fix)
        bad = sum(1 for r in self.rows if r[0] == BAD)
        warn = sum(1 for r in self.rows if r[0] == WARN)
        print('-' * 56)
        if bad:
            print(f'{bad} 项必须修（✗），{warn} 项提醒（!）。')
        elif warn:
            print(f'必备件齐了，有 {warn} 项提醒。')
        else:
            print('必备件齐了，可以进入出厂验证（VERIFICATION.md）。')
        return 1 if bad else 0


def split_frontmatter(text):
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', text, re.DOTALL)
    if not m:
        return {}, text
    fm, body = m.group(1), text[m.end():]
    data, key = {}, None
    for line in fm.split('\n'):
        km = re.match(r'^\s*([A-Za-z_][\w-]*):\s*(.*)$', line)
        if km:
            key = km.group(1)
            val = km.group(2).strip()
            data[key] = '' if val in ('|', '>', '|-', '>-') else val.strip('"\'')
        elif key and line.startswith('  ') and data.get(key) == '':
            data[key] = line.strip()
    return data, body


def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT
    rep = Report()

    # 1. 开源必备件
    required = [
        'SKILL.md', 'README.md', 'README_EN.md', 'LICENSE', 'CONTRIBUTING.md',
        'VERIFICATION.md', 'CHANGELOG.md', '.gitignore', 'package.json', '.github/workflows/ci.yml',
        'references/checks.json', 'references/checks.md', 'references/methodology.md',
        'references/report-template.md', 'references/glossary.md', 'references/usage-prompts.md',
        'scripts/run_audit.py', 'scripts/collect.mjs', 'scripts/probe.py', 'scripts/analyze.py',
        'scripts/compare.py', 'scripts/generate_release_notes.py', 'assets/report.html.tpl',
        'examples/make_fixtures.py', 'examples/ai-analysis.sample.json', 'evals/evals.json',
        '.github/workflows/release.yml',
    ]
    missing = [p for p in required if not (root / p).is_file()]
    rep.add(BAD if missing else OK, '必备件', '全部齐备' if not missing else f'缺失 {missing}')

    # 2. frontmatter 与 SKILL.md 篇幅
    text = (root / 'SKILL.md').read_text(encoding='utf-8')
    fm, body = split_frontmatter(text)
    name, desc = fm.get('name', ''), ' '.join(fm.get('description', '').split())
    if name != 'web-perf-audit-skill' or not desc:
        rep.add(BAD, 'frontmatter', 'name 应为 web-perf-audit-skill 且 description 非空')
    else:
        if len(desc) > DESC_HARD:
            rep.add(BAD, 'description', f'{len(desc)} 字符，超过上限 {DESC_HARD}', '精简触发描述')
        elif len(desc) > DESC_SOFT:
            rep.add(WARN, 'description', f'{len(desc)} 字符（建议 ≤{DESC_SOFT}，硬上限 {DESC_HARD}）')
        else:
            rep.add(OK, 'description', f'{len(desc)} 字符')
        if not fm.get('version'):
            rep.add(WARN, 'version', 'frontmatter 缺 version')
        else:
            rep.add(OK, 'version', fm['version'])
    lines = len(text.splitlines())
    if lines > LINES_HARD:
        rep.add(BAD, 'SKILL.md 篇幅', f'{lines} 行 > {LINES_HARD}', '把细节下沉到 references/')
    elif lines > LINES_SOFT:
        rep.add(WARN, 'SKILL.md 篇幅', f'{lines} 行（建议 ≤{LINES_SOFT}）')
    else:
        rep.add(OK, 'SKILL.md 篇幅', f'{lines} 行')

    # 3. 68 项规则完整性与判定器覆盖
    checks = json.loads((root / 'references/checks.json').read_text(encoding='utf-8'))
    rules = checks.get('rules', [])
    ids = [r['id'] for r in rules]
    unique = len(ids) == len(set(ids))
    rep.add(OK if len(ids) == 68 and unique else BAD, '规则 ID',
            f'{len(ids)} 项，唯一性 {unique}' if len(ids) == 68 and unique else f'{len(ids)} 项（应为 68 个唯一 ID）')
    bad_fields = [r['id'] for r in rules if not all(r.get(k) for k in ('domain', 'name', 'severity', 'metric', 'source', 'evaluator', 'root_cause', 'fix', 'gain', 'verify'))]
    rep.add(OK if not bad_fields else BAD, '规则字段', '全部齐备' if not bad_fields else f'缺字段: {bad_fields[:5]}')
    analyze = (root / 'scripts/analyze.py').read_text(encoding='utf-8')
    fns = set(re.findall(r'^def ev_(\w+)', analyze, re.M))
    missing_fns = sorted({r['evaluator'] for r in rules} - fns)
    rep.add(OK if not missing_fns else BAD, '判定器覆盖',
            f'{len(fns)} 个 evaluator 覆盖全部规则' if not missing_fns else f'缺 evaluator: {missing_fns}')
    checks_md = (root / 'references/checks.md').read_text(encoding='utf-8')
    absent_md = [i for i in ids if i not in checks_md]
    rep.add(OK if not absent_md else BAD, 'checks.md 同步', '68 项均出现在人审清单' if not absent_md else f'缺失: {absent_md[:5]}')

    # 4. 许可与第三方依赖声明
    lic = (root / 'LICENSE').read_text(encoding='utf-8')
    readme = (root / 'README.md').read_text(encoding='utf-8')
    readme_en = (root / 'README_EN.md').read_text(encoding='utf-8')
    if 'MIT License' not in lic or 'Apache-2.0' not in lic:
        rep.add(BAD, '许可声明', 'LICENSE 需含 MIT 正文与 Apache-2.0 第三方依赖声明')
    else:
        rep.add(OK, '许可声明', 'MIT + Apache-2.0 依赖与商标声明齐备')
    for label, doc in (('README.md', readme), ('README_EN.md', readme_en)):
        has = all(k in doc for k in ['为什么需要它' if label == 'README.md' else 'Why it exists',
                                      '快速开始' if label == 'README.md' else 'Quick start',
                                      '项目结构' if label == 'README.md' else 'Project structure',
                                      'Apache-2.0'])
        rep.add(OK if has else BAD, label, '章节与许可说明齐备' if has else '缺关键章节或 Apache-2.0 声明')

    # 5. 公开信息 hygiene
    leaks = []
    for name in SHIPPED_DOCS:
        p = root / name
        if p.is_file() and ABS_PATH.search(p.read_text(encoding='utf-8')):
            leaks.append(name)
    rep.add(OK if not leaks else BAD, '本机绝对路径', '未发现' if not leaks else f'出现于 {leaks}')
    gi = (root / '.gitignore').read_text(encoding='utf-8')
    ignored = 'node_modules/' in gi
    rep.add(OK if ignored else BAD, '.gitignore', '已排除 node_modules/' if ignored else '需排除 node_modules/')
    if (root / 'node_modules').exists():
        rep.add(OK if ignored else BAD, '依赖打包',
                '本地已安装 node_modules/（已被 .gitignore 排除，不会进入仓库或 skill 包）' if ignored
                else 'node_modules/ 出现在仓库中且未被忽略',
                'npm install 由使用者自行执行' if ignored else '')
    else:
        rep.add(OK, '依赖打包', '未安装 node_modules/')
    ci = (root / '.github/workflows/ci.yml').read_text(encoding='utf-8')
    rep.add(OK if 'quality_check.py' in ci and 'make_fixtures.py' in ci else BAD,
            'CI 覆盖', '含机检与样例站端到端验证' if 'quality_check.py' in ci and 'make_fixtures.py' in ci else '缺少机检或样例验证步骤')
    collect_js = (root / 'scripts/collect.mjs').read_text(encoding='utf-8')
    auto_ok = all(k in collect_js for k in ('ensureRuntime', 'WPERF_NO_AUTO_INSTALL', '--ignore-scripts'))
    rep.add(OK if auto_ok else BAD, '运行时自动安装',
            '缺失依赖时按 package.json 自动安装，支持关闭开关' if auto_ok
            else 'collect.mjs 缺少自动安装或 opt-out 逻辑')
    release_yml = (root / '.github/workflows/release.yml').read_text(encoding='utf-8')
    notes_py = (root / 'scripts/generate_release_notes.py').read_text(encoding='utf-8')
    marker = '<!-- generated-by: .github/workflows/release.yml -->'
    release_ok = all(k in release_yml for k in ('gh release create', 'RELEASE_TAG', 'quality_check.py'))
    release_ok = release_ok and marker in notes_py and marker in release_yml
    rep.add(OK if release_ok else BAD, 'Release 自动化',
            '标签触发校验、生成说明并创建/刷新 GitHub Release' if release_ok
            else 'release.yml 与 generate_release_notes.py 未正确衔接')

    return rep.dump()


if __name__ == '__main__':
    raise SystemExit(main())
