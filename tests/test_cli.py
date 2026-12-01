import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from citecheck import cli

HERE = Path(__file__).resolve().parent.parent
GOOD = str(HERE / "fixtures" / "good.md")
NO_SECTION = str(HERE / "fixtures" / "no_section.md")


class FakeGh:
    def __init__(self, repos=(), paths=()):
        self.repos, self.paths = set(repos), set(paths)

    def repo_exists(self, repo):
        return repo in self.repos

    def path_exists(self, repo, path):
        return (repo, path) in self.paths


def run(*argv, gh=None):
    out, err = io.StringIO(), io.StringIO()
    gh = gh or FakeGh()
    with mock.patch.object(cli, "GhFetcher", lambda *a, **k: gh), \
            redirect_stdout(out), redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 2
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_pass_exit_zero(self):
        gh = FakeGh({"mocasus/unprompted"}, {("mocasus/unprompted", "skills/unprompted/scripts/slop-audit.mjs")})
        code, out, _ = run("check", GOOD, gh=gh)
        self.assertEqual(code, 0)
        self.assertIn("=> PASS", out)

    def test_word_wrapped_endpoint_quoted(self):
        gh = FakeGh({"mocasus/unprompted"})
        # 空路径集合：应报 C102
        code, out, _ = run("check", GOOD, gh=gh)
        self.assertEqual(code, 1)
        self.assertIn("C102", out)

    def test_json(self):
        code, out, _ = run("check", GOOD, "--json", gh=FakeGh({"mocasus/unprompted"},
                                                    {("mocasus/unprompted", "skills/unprompted/scripts/slop-audit.mjs")}))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), [])

    def test_directory_argument(self):
        import tempfile, shutil
        d = tempfile.mkdtemp()
        shutil.copy(GOOD, os.path.join(d, "upstream.md"))
        gh = FakeGh({"mocasus/unprompted"}, {("mocasus/unprompted", "skills/unprompted/scripts/slop-audit.mjs")})
        code, out, _ = run("check", d, gh=gh)
        self.assertEqual(code, 0)
        self.assertIn("=> PASS", out)

    def test_missing_file_exit_two(self):
        code, _, err = run("check", "no-such-dir")
        self.assertEqual(code, 2)
        self.assertIn("读不了", err)

    def test_broken_doc_exit_one(self):
        code, out, _ = run("check", NO_SECTION)
        self.assertEqual(code, 1)
        self.assertIn("C105", out)


class GhFetcherShapeTest(unittest.TestCase):
    def test_api_failure_is_false_not_crash(self):
        f = cli.GhFetcher(timeout=1)
        self.assertFalse(f.repo_exists("nobody/definitely-not-a-repo-zzz-9"))

    def test_cache_short_circuits(self):
        f = cli.GhFetcher()
        with mock.patch.object(f, "_api", return_value=True) as api:
            self.assertTrue(f.repo_exists("a/b"))
            self.assertTrue(f.repo_exists("a/b"))
            self.assertEqual(api.call_count, 1)

    def test_path_is_url_quoted(self):
        f = cli.GhFetcher()
        with mock.patch.object(f, "_api", return_value=True) as api:
            f.path_exists("a/b", "dir with space/x y.md")
            endpoint = api.call_args[0][0]
            self.assertNotIn(" ", endpoint)
            self.assertTrue(endpoint.endswith("dir%20with%20space/x%20y.md"))


if __name__ == "__main__":
    unittest.main()
