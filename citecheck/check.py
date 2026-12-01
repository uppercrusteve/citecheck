"""判定。

C101 宽松许可缺 path —— 说能搬，却指不出搬哪。
C102 path 在仓库里不存在 —— 抄了别人的文件名，文件改名或根本没这文件。
C103 仓库不存在 —— 来源整个是编的。
C104 非宽松许可给了 path 却没声明只抄思路 —— 提醒，不拦。
C105 upstream.md 缺段或来源为空。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from . import model

ERROR, WARN = "error", "warn"


class Fetcher(Protocol):
    def repo_exists(self, repo: str) -> bool: ...
    def path_exists(self, repo: str, path: str) -> bool: ...


@dataclass(frozen=True)
class Issue:
    code: str
    severity: str
    where: str
    message: str


def check_text(text: str, fetcher: Fetcher, where: str = "upstream.md") -> list[Issue]:
    sources, problems = model.parse(text)
    issues = [Issue("C105", ERROR, where, p) for p in problems]
    for src in sources:
        if src.permissive and not src.path:
            issues.append(Issue("C101", ERROR, src.repo, "宽松许可必须给 path，否则没法回查搬了什么"))
        if not fetcher.repo_exists(src.repo):
            issues.append(Issue("C103", ERROR, src.repo, "仓库不存在"))
            continue
        if src.path and not fetcher.path_exists(src.repo, src.path):
            issues.append(Issue("C102", ERROR, src.repo, f"路径不存在: {src.path}"))
        if src.path and src.idea_only and "思路" not in text and "重写" not in text:
            issues.append(Issue("C104", WARN, src.repo, "非宽松许可给了 path，正文却没声明只抄思路"))
    return issues


def failing(issues: list[Issue]) -> bool:
    return any(i.severity == ERROR for i in issues)
