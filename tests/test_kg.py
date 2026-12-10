import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kg import harvest as H  # noqa: E402
from kg import search as S  # noqa: E402
from kg import vault as V  # noqa: E402
from kg.cli import main  # noqa: E402


def note(vault, title, body="", **meta):
    meta = {"title": title, "type": "concept", "status": "auto", **meta}
    p = Path(vault) / "notes" / f"{title}.md"
    p.write_text(V.dump(meta, body), encoding="utf-8")
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()  # Windows temp dirs can be 8.3 short names
        (self.root / ".git").mkdir()
        V.init(self.root)
        self.v = self.root / "knowledge"

    def tearDown(self):
        self.tmp.cleanup()


class VaultTest(Base):
    def test_init_creates_vault_and_is_idempotent(self):
        for f in (".kg.json", ".gitignore", ".obsidian/app.json", "README.md", "index.md"):
            self.assertTrue((self.v / f).exists(), f)
        self.assertEqual(V.init(self.root), [])
        self.assertEqual(V.find_vault(self.root / "knowledge" / "notes"), self.v)

    def test_parse_roundtrip_and_lists(self):
        meta, body = V.parse("---\ntitle: A\naliases: [b, 'c d']\ntags:\n  - x\n  - y\nstatus: auto  # c\n---\n\nhi")
        self.assertEqual(meta, {"title": "A", "aliases": ["b", "c d"], "tags": ["x", "y"], "status": "auto"})
        self.assertEqual(body, "hi")
        self.assertEqual(V.parse(V.dump(meta, body)), (meta, body))

    def test_links_forms(self):
        self.assertEqual(V.links("[[A]] [[dir/B|b]] [[C#h]] [[D^x]]"), ["A", "B", "C", "D"])

    def test_new_refuses_duplicate_alias(self):
        note(self.v, "Trial", aliases=["essai"])
        path, created = V.new(self.v, "Essai")
        self.assertFalse(created)
        self.assertEqual(path.stem, "Trial")
        path, created = V.new(self.v, "Churn", aliases=["attrition"], description="lost customers")
        self.assertTrue(created)
        self.assertEqual(V.parse(path.read_text())[0]["description"], "lost customers")

    def test_slug_keeps_titles_readable(self):
        self.assertEqual(V.slug("Package manager: pnpm"), "Package manager pnpm")
        self.assertEqual(V.slug("a/b?"), "a b")

    def test_check_finds_problems(self):
        note(self.v, "Good", "see [[Bad]]")
        note(self.v, "Bad", "mail a.b@example.com and [[Missing]]", status="weird")
        (self.v / "notes" / "NoMeta.md").write_text("plain")
        problems = "\n".join(V.check(self.v))
        for expected in ("broken link [[Missing]]", "contains an email", "status `weird`", "NoMeta.md: missing `title`"):
            self.assertIn(expected, problems)
        self.assertNotIn("Good.md", problems)

    def test_propose_appends(self):
        p = note(self.v, "Fact", "old", status="verified")
        V.propose(p, "new info")
        self.assertIn("old", p.read_text())
        self.assertIn("## Proposed update (", p.read_text())

    def test_index_lists_notes(self):
        note(self.v, "Trial", aliases=["essai"], description="free period")
        V.write_index(self.v)
        self.assertIn("- [[Trial]] (aka essai) `auto`: free period", (self.v / "index.md").read_text())


class SearchTest(Base):
    def setUp(self):
        super().setUp()
        note(self.v, "Résumé", "Summary of a candidate. See [[Hiring]].", aliases=["CV"])
        note(self.v, "Hiring", "How we hire. Links [[Résumé]] and [[Onboarding]].")
        note(self.v, "Onboarding", "First week checklist.")
        note(self.v, "Billing", "Invoices and payments.")

    def test_accent_free_query_finds_note(self):
        for rank in (S.fts5_rank, S.bm25_rank):
            notes = V.load(self.v)
            hits = [notes[i]["title"] for i in rank(notes, "resume")]
            self.assertEqual(hits[0], "Résumé", rank.__name__)

    def test_plural_and_alias(self):
        notes = V.load(self.v)
        self.assertEqual(notes[S.bm25_rank(notes, "invoice")[0]]["title"], "Billing")
        self.assertEqual(notes[S.fts5_rank(notes, "invoices")[0]]["title"], "Billing")
        self.assertEqual(notes[S.fts5_rank(notes, "cv")[0]]["title"], "Résumé")

    def test_query_syntax_is_escaped(self):
        notes = V.load(self.v)
        S.fts5_rank(notes, 'AND "OR ( - NEAR*')  # must not raise

    def test_neighbours_via_links_and_backlinks(self):
        r = S.search(self.v, "resume", k=1)
        self.assertEqual([n["title"] for n in r["hits"]], ["Résumé"])
        self.assertEqual([n["title"] for n in r["neighbours"]], ["Hiring"])

    def test_rrf_and_pagerank(self):
        self.assertEqual(S.rrf([[1, 2, 3], [3, 1, 2]])[0], 1)
        pr = S.pagerank({"a": {"b"}, "b": {"a", "c"}, "c": {"b"}, "d": set()}, ["a"])
        self.assertGreater(pr["b"], pr["c"])
        self.assertNotIn("d", pr)

    def test_graph_tier_changes_engine_without_imports(self):
        r = S.search(self.v, "resume", cfg={"graph": True})
        self.assertTrue(r["engine"].endswith("+graph"))
        self.assertNotIn("fastembed", sys.modules)

    def test_cosine_rank(self):
        self.assertEqual(S.cosine_rank([[1, 0], [0, 1]], [0.1, 1]), [1, 0])

    def test_speed_1000_notes(self):
        for i in range(1000):
            note(self.v, f"Note {i}", f"Body {i} about topic{i % 50} and [[Note {(i + 1) % 1000}]].")
        t = time.perf_counter()
        r = S.search(self.v, "topic7")
        self.assertLess(time.perf_counter() - t, 2.0)
        self.assertTrue(r["hits"])


class HarvestTest(unittest.TestCase):
    def test_candidates_from_session_log(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as repo:
            import re
            d = Path(home) / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(Path(repo).resolve()))
            d.mkdir(parents=True)
            lines = [
                {"type": "user", "timestamp": "2026-01-01", "message": {"content": "No, always use the staging DB, mail x@y.io"}},
                {"type": "user", "timestamp": "2026-01-01", "message": {"content": "please list files"}},
                {"type": "assistant", "timestamp": "2026-01-01", "message": {"content": [
                    {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "make test"}}]}},
                {"type": "user", "timestamp": "2026-01-01", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "make: no rule"}]}},
                {"type": "user", "timestamp": "2025-01-01", "message": {"content": "never old"}},
            ]
            (d / "s1.jsonl").write_text("\n".join(map(json.dumps, lines)) + "\n{truncated")
            c = H.candidates(repo, since="2025-06-01", home=home)
            self.assertEqual(c["sessions"], 1)
            self.assertEqual(len(c["corrections"]), 1)
            self.assertIn("<email>", c["corrections"][0]["text"])
            self.assertEqual(c["errors"][0]["tool"], "Bash")
            self.assertIn("make test", c["errors"][0]["input"])


class OpenPrTest(unittest.TestCase):
    def test_finds_open_harvest_branch_only(self):
        from unittest import mock
        out = mock.Mock(stdout="feat/x\nharvest/20261210-1552\n")
        with mock.patch.object(H.shutil, "which", return_value="/bin/gh"), \
                mock.patch.object(H.subprocess, "run", return_value=out):
            self.assertEqual(H.open_pr("."), "harvest/20261210-1552")
        out.stdout = "feat/x\n"
        with mock.patch.object(H.shutil, "which", return_value="/bin/gh"), \
                mock.patch.object(H.subprocess, "run", return_value=out):
            self.assertIsNone(H.open_pr("."))


class CliTest(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as repo:
            subprocess.run(["git", "init", "-q", repo], check=True)
            kg = [sys.executable, str(ROOT / "bin" / "kg")]
            run = lambda *a: subprocess.run(kg + list(a), cwd=repo, capture_output=True, text=True)  # noqa: E731
            self.assertEqual(run("init").returncode, 0)
            self.assertEqual(run("new", "Trial", "--alias", "essai", "--desc", "free period").returncode, 0)
            self.assertNotEqual(run("new", "essai").returncode, 0)
            self.assertIn("Trial", run("search", "essai").stdout)
            self.assertEqual(run("index").returncode, 0)
            self.assertEqual(run("check").stdout.strip(), "ok")
            self.assertIn("graph: on", run("enable", "graph").stdout)
            ctx = subprocess.run(kg + ["context"], cwd=repo, capture_output=True, text=True,
                                 env={**os.environ, "CLAUDE_PROJECT_DIR": repo}).stdout
            self.assertIn("kg search", ctx)
            self.assertIn("[[Trial]]", ctx)

    def test_context_silent_without_vault(self):
        with tempfile.TemporaryDirectory() as repo:
            (Path(repo) / ".git").mkdir()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                os.environ["CLAUDE_PROJECT_DIR"] = repo
                try:
                    main(["context"])
                finally:
                    del os.environ["CLAUDE_PROJECT_DIR"]
            self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
