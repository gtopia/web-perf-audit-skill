#!/usr/bin/env python3
"""从 commit 信息生成 GitHub Release notes（零依赖，Python 3.9+）。

Skill 仓库的 commit 以中英文自然语言为主、不强制 Conventional Commits，
因此分类以「兼容 Conventional Commits 前缀 → 中英文主题词与动词规则 → 改动文件路径」三级推断；
此外会剔除 `Initial commit` 及仓库内成对的 Revert，避免发布说明出现噪音。

用法:
    python3 scripts/generate_release_notes.py --tag v1.0.0
    python3 scripts/generate_release_notes.py --tag v1.1.0 --repo owner/name --output /tmp/notes.md
    python3 scripts/generate_release_notes.py --tag v1.0.0 --self-test
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
STABLE_TAG = re.compile(r"^v\d+\.\d+\.\d+$")
GENERATED_MARKER = "<!-- generated-by: .github/workflows/release.yml -->"

CATEGORIES: List[Tuple[str, str]] = [
    ("features", "新增能力"),
    ("rules", "规则与检查项"),
    ("fixes", "问题修复"),
    ("improvements", "改进与统一"),
    ("documentation", "文档"),
    ("maintenance", "质量与工程"),
    ("other", "其他变更"),
]
CATEGORY_TITLES = dict(CATEGORIES)

CONVENTIONAL_TYPES = {
    "feat": "features",
    "fix": "fixes",
    "revert": "fixes",
    "perf": "improvements",
    "refactor": "improvements",
    "style": "improvements",
    "docs": "documentation",
    "build": "maintenance",
    "ci": "maintenance",
    "chore": "maintenance",
    "test": "maintenance",
}

CONVENTIONAL_SUBJECT = re.compile(r"^(\w+)(?:\([^)]+\))?!?:\s*.+")
REVERT_SUBJECT = re.compile(r'^Revert\s+"(.+)"', re.I)
REVERT_BODY = re.compile(r"This reverts commit ([0-9a-f]{7,40})\.", re.I)
NOISE_SUBJECTS = {"initial commit"}

# 主体分类规则：顺序即优先级（先具体、后宽泛）
SUBJECT_RULES: List[Tuple[str, re.Pattern]] = [
    ("fixes", re.compile(
        r"^(?:fix(?:es|ed|ing)?|resolve(?:s|d)?|correct(?:s|ed)?|prevent(?:s|ed)?|"
        r"repair(?:s|ed)?|patch|revert)\b|^(?:修复|修正|解决|修补|回退|撤销)"
    )),
    ("rules", re.compile(
        r"\bWPERF-[A-Z0-9]+-\d+\b|\b(?:checklist|rule engine|evaluator|core web vitals)\b|"
        r"检查项|清单|规则引擎|判定器|68 项|核心指标"
    )),
    ("maintenance", re.compile(
        r"\b(?:ci|workflow|github actions|quality checks?|badges?|gitignore|fixtures?|"
        r"copyright|license|release|coverage|cache|dependencies|version|lighthouse)\b|"
        r"机检|工作流|徽章|忽略|样例|测试|依赖|发布|版权|许可|自动安装"
    )),
    ("documentation", re.compile(
        r"\b(?:readmes?|docs?|documentation|changelog|contributing|verification|"
        r"document|translate|translation|terminology|glossary|installation|invocation)\b|"
        r"文档|说明|指南|术语|模板|交接|翻译|README|CHANGELOG"
    )),
    ("improvements", re.compile(
        r"^(?:standardize|normalize|unify|refactor|improve|refine|simplify|optimize|"
        r"enhance|reorganize|restructure|polish|streamline|clean\s*up|remove|replace|"
        r"exclude|update|adjust)\b|^(?:统一|规范|优化|重构|精简|清理|排除|调整|改进)"
    )),
    ("features", re.compile(
        r"^(?:add|introduce|support|enable|allow|implement|create|build|include|provide|"
        r"export|show)\b|^(?:新增|添加|支持|引入|实现|建立|补全|导出)"
    )),
]

DOC_PATH = re.compile(r"^(?:README|CHANGELOG|CONTRIBUTING|VERIFICATION|LICENSE)|\.md$", re.I)
MAINT_PATH = re.compile(r"^\.github/|^\.gitignore$|^package\.json$|quality_check\.py$|make_fixtures\.py$|generate_release_notes\.py$")
RULE_PATH = re.compile(r"^references/(?:checks\.json|checks\.md)$|^scripts/(?:analyze\.py|compare\.py)$|^evals/")
CODE_PATH = re.compile(r"^(?:scripts/|examples/|assets/)")


def git(args: List[str], cwd: Path) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    ).stdout.strip()


def is_ancestor(ancestor: str, descendant: str, cwd: Path) -> bool:
    try:
        git(["merge-base", "--is-ancestor", ancestor, descendant], cwd)
        return True
    except subprocess.CalledProcessError:
        return False


def find_previous_tag(ref: str, cwd: Path, exclude: Optional[str] = None) -> Optional[str]:
    tags = [
        item.strip()
        for item in git(["tag", "--list", "v[0-9]*.[0-9]*.[0-9]*", "--sort=-v:refname"], cwd).splitlines()
        if STABLE_TAG.match(item.strip()) and item.strip() != exclude
    ]
    for candidate in tags:
        if is_ancestor(candidate, ref, cwd):
            return candidate
    return None


def conventional_type(subject: str) -> Optional[str]:
    match = CONVENTIONAL_SUBJECT.match(subject)
    return match.group(1).lower() if match else None


def classify_by_path(files: List[str]) -> Optional[str]:
    """仅当全部改动文件都落在同一职责区域时才用路径兜底，避免误判混合提交。"""
    if not files:
        return None
    if all(DOC_PATH.search(f) for f in files):
        return "documentation"
    if any(MAINT_PATH.search(f) for f in files) and all(
        MAINT_PATH.search(f) or DOC_PATH.search(f) for f in files
    ):
        return "maintenance"
    if all(RULE_PATH.search(f) for f in files):
        return "rules"
    if all(CODE_PATH.search(f) for f in files):
        return "features"
    return None


def classify_commit(subject: str, files: Optional[List[str]] = None) -> str:
    ctype = conventional_type(subject)
    if ctype in CONVENTIONAL_TYPES:
        return CONVENTIONAL_TYPES[ctype]
    for category, pattern in SUBJECT_RULES:
        if pattern.search(subject):
            return category
    return classify_by_path(files or []) or "other"


def get_commit_files(sha: str, cwd: Path) -> List[str]:
    return [
        line.strip()
        for line in git(["show", "--pretty=format:", "--name-only", sha], cwd).splitlines()
        if line.strip()
    ]


def get_commits(previous_tag: Optional[str], ref: str, cwd: Path) -> List[Dict[str, str]]:
    rev_range = f"{previous_tag}..{ref}" if previous_tag else ref
    output = git(["log", rev_range, "--no-merges", "--format=%H%x1f%s%x1f%b%x1e"], cwd)
    commits: List[Dict[str, str]] = []
    for entry in output.split("\x1e"):
        parts = [part.strip() for part in entry.strip().split("\x1f")]
        if len(parts) < 2 or not parts[0]:
            continue
        sha, subject = parts[0], parts[1]
        body = parts[2] if len(parts) > 2 else ""
        if subject.lower() in NOISE_SUBJECTS:
            continue
        commits.append({"hash": sha, "subject": subject, "body": body})

    # 剔除成对的 Revert 与被回滚提交（净效果为零）
    reverted_prefixes = {
        m.group(1)[:7]
        for c in commits
        for m in [REVERT_BODY.search(c["body"])]
        if m
    }
    reverted_in_range = any(
        c["hash"].startswith(prefix) for c in commits for prefix in reverted_prefixes
    )
    if reverted_in_range:
        commits = [
            c for c in commits
            if not any(c["hash"].startswith(prefix) for prefix in reverted_prefixes)
            and not (REVERT_SUBJECT.match(c["subject"]) and REVERT_BODY.search(c["body"]))
        ]
    return commits


def extract_changelog_highlights(changelog: Path, version: str) -> str:
    """读取 CHANGELOG.md 中对应版本的亮点段落，作为发布说明开头。"""
    if not changelog.exists():
        return ""
    lines = changelog.read_text(encoding="utf-8").splitlines()
    heading = re.compile(rf"^##\s+v?{re.escape(version)}(?:\s|（|\(|$)")
    start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start:end]).strip()


def infer_repo_slug(cwd: Path) -> Optional[str]:
    try:
        remote = git(["remote", "get-url", "origin"], cwd)
        match = re.search(r"github\.com[:/]([^/]+\/[^/.]+?)(?:\.git)?$", remote)
        if match:
            return match.group(1)
    except subprocess.CalledProcessError:
        pass
    return os.environ.get("GITHUB_REPOSITORY") or None


def format_subject(subject: str) -> str:
    if CONVENTIONAL_SUBJECT.match(subject) or re.fullmatch(r"[a-z0-9._-]+", subject):
        return subject
    if subject and subject[0].isascii() and subject[0].isalpha() and subject[0].islower():
        return subject[0].upper() + subject[1:]
    return subject


def format_release_notes(
    commits: List[Dict[str, str]],
    tag: str,
    previous_tag: Optional[str],
    repo_slug: Optional[str],
    highlights: str = "",
    cwd: Optional[Path] = None,
) -> str:
    workdir = cwd or ROOT
    grouped: Dict[str, List[Dict[str, str]]] = {key: [] for key, _ in CATEGORIES}
    for commit in commits:
        files = get_commit_files(commit["hash"], workdir)
        grouped[classify_commit(commit["subject"], files)].append(
            {**commit, "subject": format_subject(commit["subject"])}
        )

    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    lines: List[str] = []
    if highlights:
        lines.extend([highlights, ""])
    lines.extend(["## 提交明细", ""])
    for key, title in CATEGORIES:
        items = grouped[key]
        if not items:
            continue
        lines.extend([f"### {title}", ""])
        for item in items:
            short = item["hash"][:7]
            if repo_slug:
                url = f"{server}/{repo_slug}/commit/{item['hash']}"
                lines.append(f"- {item['subject']} ([`{short}`]({url}))")
            else:
                lines.append(f"- {item['subject']} (`{short}`)")
        lines.append("")

    if not commits:
        lines.append("_本次发布没有可归类的提交。_", "")

    if repo_slug:
        url = (
            f"{server}/{repo_slug}/compare/{previous_tag}...{tag}"
            if previous_tag
            else f"{server}/{repo_slug}/commits/{tag}"
        )
        lines.append(f"**完整变更对比**：{url}")
        lines.append("")

    lines.append(GENERATED_MARKER)
    return "\n".join(lines).strip() + "\n"


def generate_release_notes(options: argparse.Namespace) -> Tuple[str, Optional[str], int]:
    cwd = Path(options.cwd).resolve() if options.cwd else ROOT
    tag = options.tag or os.environ.get("GITHUB_REF_NAME", "")
    if not tag:
        raise ValueError("缺少 tag：请传入 --tag 或设置 GITHUB_REF_NAME")
    if not STABLE_TAG.match(tag):
        raise ValueError(f"不是稳定的 semver 标签：{tag}")

    ref = options.ref or tag
    previous_tag = options.from_tag if options.from_tag else find_previous_tag(ref, cwd, exclude=tag)
    if previous_tag and not is_ancestor(previous_tag, ref, cwd):
        raise ValueError(f"--from {previous_tag} 不是 {ref} 的祖先提交")

    commits = get_commits(previous_tag, ref, cwd)
    repo_slug = options.repo or infer_repo_slug(cwd)
    highlights = "" if options.no_changelog else extract_changelog_highlights(
        cwd / "CHANGELOG.md", tag.lstrip("v")
    )
    notes = format_release_notes(commits, tag, previous_tag, repo_slug, highlights, cwd)
    return notes, previous_tag, len(commits)


def self_test() -> int:
    cases = [
        ("feat: add auto-install runtime", "features"),
        ("fix: handle redirect chains", "fixes"),
        ("docs: update installation steps", "documentation"),
        ("ci: pin python version", "maintenance"),
        ("Update .gitignore", "maintenance"),
        ("Update package.json runtime dependencies", "maintenance"),
        ("Standardize Agent terminology across docs and scripts", "documentation"),
        ("报告输出模板与 AI 整改交接", "documentation"),
        ("新增 WPERF-RUM-05 检查项", "rules"),
        ("修复复检 diff 误报", "fixes"),
        ("优化内容抽样逻辑", "improvements"),
        ("web-perf-audit-skill", "other"),
    ]
    failures = [(subject, classify_commit(subject), expected) for subject, expected in cases
                if classify_commit(subject) != expected]
    for subject, got, expected in failures:
        print(f"FAIL {subject!r}: got {got}, expected {expected}", file=sys.stderr)
    print(f"classify_commit: {len(cases) - len(failures)}/{len(cases)} passed")
    return 1 if failures else 0


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate GitHub Release notes from commits")
    parser.add_argument("--tag", help="稳定 semver 标签，例如 v1.0.0（默认取 GITHUB_REF_NAME）")
    parser.add_argument("--from", dest="from_tag", help="起始标签；省略时自动找上一个稳定标签")
    parser.add_argument("--ref", help="结束引用（默认与 --tag 相同）")
    parser.add_argument("--repo", help="owner/name；省略时从 origin 或 GITHUB_REPOSITORY 推断")
    parser.add_argument("--cwd", help="仓库根目录（默认脚本所在仓库根）")
    parser.add_argument("--output", help="输出文件路径；省略时打印到标准输出")
    parser.add_argument("--no-changelog", action="store_true", help="不附带 CHANGELOG.md 的版本亮点")
    parser.add_argument("--self-test", action="store_true", help="运行分类规则自测")
    return parser.parse_args(argv)


def main() -> int:
    options = parse_args()
    if options.self_test:
        return self_test()
    try:
        notes, previous_tag, count = generate_release_notes(options)
    except (ValueError, subprocess.CalledProcessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if options.output:
        target = Path(options.output)
        if not target.is_absolute():
            target = (Path(options.cwd).resolve() if options.cwd else ROOT) / target
        target.write_text(notes, encoding="utf-8")
        print(
            f"Generated {count} commit entries ({previous_tag or 'initial'} -> {options.tag}) at {target}",
            file=sys.stderr,
        )
    else:
        sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
