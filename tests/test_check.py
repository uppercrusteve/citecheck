import unittest

from citecheck import check, model
from citecheck.check import Issue

DOC = """# 上游

## 来源

- repo: owner/repo
  took: 借了实现
  license: MIT
  path: src/a.py
"""


class FakeFetcher:
    def __init__(self, repos=(), paths=()):
        self.repos = set(repos)
        self.paths = set(paths)
        self.calls = 0

    def repo_exists(self, repo):
        self.calls += 1
        return repo in self.repos

    def path_exists(self, repo, path):
        self.calls += 1
        return (repo, path) in self.paths


class ParseTest(unittest.TestCase):
    def test_reads_fields(self):
        src, problems = model.parse(DOC)
        self.assertEqual(problems, [])
        self.assertEqual(src[0].repo, "owner/repo")
        self.assertEqual(src[0].path, "src/a.py")
        self.assertTrue(src[0].permissive)

    def test_missing_section(self):
        src, problems = model.parse("- repo: a/b\n")
        self.assertEqual(src, [])
        self.assertIn("缺「## 来源」段", problems)

    def test_section_stops_at_next_heading(self):
        doc = DOC + "\n## 我们加了什么\n\n- repo: sneaky/other\n  license: MIT\n"
        src, _ = model.parse(doc)
        self.assertEqual([s.repo for s in src], ["owner/repo"])

    def test_bad_repo_shape(self):
        src, problems = model.parse("## 来源\n\n- repo: not-a-repo\n  license: MIT\n")
        self.assertEqual(src, [])
        self.assertTrue(any("owner/repo" in p for p in problems))

    def test_field_before_repo_flagged(self):
        src, problems = model.parse("## 来源\n\n- took: 无主\n- repo: a/b\n")
        self.assertEqual([s.repo for s in src], ["a/b"])
        self.assertTrue(any("没有归属" in p for p in problems))

    def test_duplicate_repo_flagged(self):
        doc = "## 来源\n\n- repo: a/b\n  license: MIT\n  path: x\n- repo: a/b\n  license: MIT\n  path: y\n"
        _, problems = model.parse(doc)
        self.assertTrue(any("重复" in p for p in problems))

    def test_idea_only_classification(self):
        self.assertTrue(model.Source(repo="a/b", license="AGPL-3.0").idea_only)
        self.assertFalse(model.Source(repo="a/b", license="MIT").idea_only)


class CheckTest(unittest.TestCase):
    def test_permissive_with_live_path_passes(self):
        f = FakeFetcher({"owner/repo"}, {("owner/repo", "src/a.py")})
        self.assertEqual(check.check_text(DOC, f), [])

    def test_permissive_without_path_fails(self):
        doc = "## 来源\n\n- repo: owner/repo\n  took: x\n  license: MIT\n"
        issues = check.check_text(doc, FakeFetcher({"owner/repo"}))
        self.assertEqual([i.code for i in issues], ["C101"])
        self.assertTrue(check.failing(issues))

    def test_missing_path_fails(self):
        issues = check.check_text(DOC, FakeFetcher({"owner/repo"}))
        self.assertEqual([i.code for i in issues], ["C102"])

    def test_missing_repo_fails_once(self):
        issues = check.check_text(DOC, FakeFetcher())
        self.assertEqual([i.code for i in issues], ["C103"])
        self.assertTrue(check.failing(issues))

    def test_idea_only_path_without_declaration_warns_only(self):
        doc = "## 来源\n\n- repo: owner/repo\n  took: x\n  license: AGPL-3.0\n  path: src/a.py\n"
        issues = check.check_text(doc, FakeFetcher({"owner/repo"}, {("owner/repo", "src/a.py")}))
        self.assertEqual([i.code for i in issues], ["C104"])
        self.assertFalse(check.failing(issues))

    def test_idea_only_with_declaration_is_clean(self):
        doc = "## 来源\n\n- repo: owner/repo\n  took: x\n  license: AGPL-3.0\n  path: src/a.py\n\n只抄思路，重写。\n"
        self.assertEqual(check.check_text(doc, FakeFetcher({"owner/repo"}, {("owner/repo", "src/a.py")})), [])

    def test_broken_doc_reports_c105(self):
        issues = check.check_text("# 空\n", FakeFetcher())
        self.assertIn("C105", [i.code for i in issues])

    def test_fetcher_not_called_for_absent_repo_paths(self):
        f = FakeFetcher()
        check.check_text(DOC, f)
        self.assertEqual(f.calls, 1)  # 只问了 repo，路径检查被 continue 跳过

    def test_severity_shape(self):
        issues = check.check_text(DOC, FakeFetcher())
        self.assertIsInstance(issues[0], Issue)
        self.assertIn(issues[0].severity, ("error", "warn"))


if __name__ == "__main__":
    unittest.main()
