"""命令行入口。退出码 0 通过 / 1 有问题 / 2 读不了或用法错。"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.parse

from . import check as checker

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


class GhFetcher:
    """走 gh api，结果进缓存。仓库名与路径都先校验形状，避免拼出别的接口。"""

    def __init__(self, timeout: int = 20):
        self.timeout = timeout
        self._cache: dict[tuple[str, str], bool] = {}

    def _api(self, endpoint: str) -> bool:
        try:
            r = subprocess.run(["gh", "api", endpoint], capture_output=True, timeout=self.timeout)
        except (OSError, subprocess.TimeoutExpired):
            return False
        return r.returncode == 0

    def repo_exists(self, repo: str) -> bool:
        key = ("repo", repo)
        if key not in self._cache:
            self._cache[key] = self._api(f"repos/{repo}")
        return self._cache[key]

    def path_exists(self, repo: str, path: str) -> bool:
        key = ("path", f"{repo}/{path}")
        if key not in self._cache:
            safe = urllib.parse.quote(path.strip("/"), safe="/")
            self._cache[key] = self._api(f"repos/{repo}/contents/{safe}")
        return self._cache[key]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="citecheck", description="upstream.md 的上游路径得真能点开")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="检查若干目录的 upstream.md")
    c.add_argument("dirs", nargs="+")
    c.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    fetcher = GhFetcher()
    issues = []
    for d in args.dirs:
        p = d if os.path.isfile(d) else os.path.join(d, "upstream.md")
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError as exc:
            print(f"读不了 {p}: {exc}", file=sys.stderr)
            return 2
        issues.extend(checker.check_text(text, fetcher, p))

    if args.json:
        print(json.dumps([vars(i) for i in issues], ensure_ascii=False, indent=2))
    else:
        for i in issues:
            print(f"{i.severity:5} {i.code} {i.where}: {i.message}")
        print(f"=> {'FAIL' if checker.failing(issues) else 'PASS'} ({len(issues)} 条)")
    return 1 if checker.failing(issues) else 0
