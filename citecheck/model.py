"""upstream.md 的结构解析。

只认「## 来源」段里的列表块，每块以 `repo:` 起，`took:` / `license:` / `path:` 收。
宽松许可以外的上游，`path:` 可以省；宽松许可必须给路径——允许搬，就得让人能点开看搬了什么。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PERMISSIVE = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "Unlicense", "CC0-1.0"}
IDEA_ONLY = {"GPL-3.0", "GPL-2.0", "AGPL-3.0", "LGPL-3.0", "MPL-2.0", "EUPL-1.2", "none", "NOASSERTION"}
REPO_RX = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
FIELD_RX = re.compile(r"^\s*(?:[-*]\s*)?(repo|took|license|path)\s*:\s*(.+?)\s*$")


@dataclass
class Source:
    repo: str = ""
    took: str = ""
    license: str = ""
    path: str = ""

    @property
    def permissive(self) -> bool:
        return self.license in PERMISSIVE

    @property
    def idea_only(self) -> bool:
        return self.license in IDEA_ONLY or bool(self.license) and self.license not in PERMISSIVE


def parse(text: str) -> tuple[list[Source], list[str]]:
    """返回 (来源列表, 结构问题)。"""
    problems: list[str] = []
    if "## 来源" not in text:
        return [], ["缺「## 来源」段"]

    section = text.split("## 来源", 1)[1]
    for stop in ("\n## ",):
        if stop in section:
            section = section.split(stop, 1)[0]

    sources: list[Source] = []
    cur: Source | None = None
    for lineno, raw in enumerate(section.splitlines(), 1):
        m = FIELD_RX.match(raw)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip("` ")
        if key == "repo":
            if not REPO_RX.match(val):
                problems.append(f"来源段第 {lineno} 行 repo 写不成 owner/repo: {val!r}")
                cur = None
                continue
            cur = Source(repo=val)
            sources.append(cur)
            continue
        if cur is None:
            problems.append(f"来源段第 {lineno} 行 {key} 没有归属的 repo")
            continue
        setattr(cur, "license" if key == "license" else key, val)

    if not sources:
        problems.append("来源段没有 owner/repo 行")
    seen: set[str] = set()
    for s in sources:
        if s.repo in seen:
            problems.append(f"{s.repo} 重复登记")
        seen.add(s.repo)
    return sources, problems
