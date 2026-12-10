"""`kg` command line."""
import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

from . import harvest as H
from . import search as S
from . import vault as V

KG = Path(__file__).resolve().parent.parent / "bin" / "kg"

RULES = """Knowledge base: this repo has knowledge/ (an Obsidian vault of linked notes).
- Before a task: run `kg search "<topic>"` (retry with synonyms / the other language) and read the notes it points to.
- While working: when you learn something reusable (definition, decision, where something lives, dead end,
  user correction or preference), save it in the same turn: `kg new "Title" --type <type> --alias ... --desc ...`,
  then write the body with [[wikilinks]]. If `kg new` reports an existing note, update that note instead.
- Never rewrite a `status: verified` note: use `kg propose "<path>" "<text>"`.
- No emails or private people's names in notes. Run `kg index` and `kg check` after writing."""


def need(module, package):
    """Import an opt-in dependency, or re-run this command under `uv run --with <package>`."""
    try:
        __import__(module)
    except ImportError:
        if os.environ.get("KG_REEXEC") or not shutil.which("uv"):
            sys.exit(f"needs `{package}`: pip install '{package}' (or install uv to fetch it automatically)")
        os.environ["KG_REEXEC"] = "1"
        os.execvp("uv", ["uv", "run", "--quiet", "--no-project", "--with", package,
                         "python", str(KG), *sys.argv[1:]])


def vault_or_exit():
    v = V.find_vault()
    if not v:
        sys.exit("no knowledge/ vault here: run `kg init` at the repo root")
    return v


def line(n, vault):
    desc = f" — {n['description']}" if n["description"] else ""
    return f"{n['title']} [{n['type']}, {n['status']}] {n['path'].relative_to(vault.parent)}{desc}"


def cmd_init(a):
    created = V.init(".")
    print("\n".join(f"created {c}" for c in created) or "knowledge/ already set up")
    print("Open knowledge/ in Obsidian to see the graph. Commit it to share with the team.")


def cmd_context(a):
    """SessionStart hook: rules + index when a vault exists; silent otherwise."""
    v = V.find_vault(os.environ.get("CLAUDE_PROJECT_DIR", "."))
    if not v:
        return
    lines = V.index_lines(V.load(v))
    shown = lines[: a.max_lines]
    more = f"\n… {len(lines) - len(shown)} more: use `kg search`." if len(lines) > len(shown) else ""
    print(f"{RULES}\n`kg` is `{KG}` if not on PATH.\n\nIndex of knowledge/ ({len(lines)} notes):\n"
          + "\n".join(shown) + more)


def cmd_search(a):
    v = vault_or_exit()
    cfg = V.config(v)
    if cfg.get("embeddings"):
        need("fastembed", "fastembed")
    t = time.perf_counter()
    r = S.search(v, " ".join(a.query), k=a.k, cfg=cfg)
    if a.json:
        conv = lambda n: {"title": n["title"], "path": str(n["path"]), "type": n["type"],  # noqa: E731
                          "status": n["status"], "description": n["description"]}
        print(json.dumps({"engine": r["engine"], "hits": [conv(n) for n in r["hits"]],
                          "neighbours": [conv(n) for n in r["neighbours"]]}, indent=1))
        return
    if not r["hits"]:
        print("no match: try synonyms, the other language, or `kg new` if this is new knowledge")
        return
    print("\n".join(f"{i}. {line(n, v)}" for i, n in enumerate(r["hits"], 1)))
    if r["neighbours"]:
        print("\nLinked notes:\n" + "\n".join(f"- {line(n, v)}" for n in r["neighbours"]))
    print(f"\n({r['engine']}, {time.perf_counter() - t:.2f}s)")


def cmd_new(a):
    v = vault_or_exit()
    path, created = V.new(v, a.title, a.type, a.alias, a.desc or "",
                          folder="sources" if a.type == "source" else "notes")
    if created:
        print(f"created {path.relative_to(v.parent)}: write the body; other notes link to it as [[{path.stem}]]")
    else:
        sys.exit(f"exists: {path.relative_to(v.parent)} (update it instead)")


def cmd_propose(a):
    V.propose(a.path, a.text)
    print(f"appended a proposed update to {a.path}")


def cmd_index(a):
    print(f"index.md: {V.write_index(vault_or_exit())} notes")


def cmd_check(a):
    problems = V.check(vault_or_exit())
    print("\n".join(problems) or "ok")
    sys.exit(1 if problems else 0)


def cmd_toggle(a):
    v = vault_or_exit()
    cfg = V.config(v)
    cfg[a.tier] = a.cmd == "enable"
    V.save_config(v, cfg)
    print(f"{a.tier}: {'on' if cfg[a.tier] else 'off'}")
    if a.tier == "embeddings" and cfg[a.tier]:
        print(f"first search downloads {cfg['embedding_model']} (~220 MB, once); vectors cache in knowledge/.cache/")


def cmd_ingest(a):
    need("markitdown", "markitdown[all]")
    from .ingest import ingest
    v = vault_or_exit()
    for path, created in ingest(v, a.files):
        print(f"{'created' if created else 'exists'} {path.relative_to(v.parent)}")
    print("Next: read each source note and write concept/decision notes that link to it with [[...]].")


def cmd_harvest(a):
    v = vault_or_exit()
    cands = H.candidates(v.parent, since=V.config(v).get("last_harvest"))
    if a.apply:
        if not (cands["corrections"] or cands["errors"]):
            print("nothing new to harvest")
            return
        pending = H.open_pr(v.parent)
        if pending:
            print(f"skipped: harvest PR from {pending} is still open; merge or close it first")
            return
        print(f"opened PR from branch {H.apply(v.parent, cands, KG)}")
    else:
        print(json.dumps(cands, indent=1, ensure_ascii=False))


def cmd_site(a):
    from .site import site
    print(f"site: {site(vault_or_exit(), serve=a.serve)}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="kg", description="Self-improving knowledge base in knowledge/")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create knowledge/ in the current repo").set_defaults(f=cmd_init)
    c = sub.add_parser("context", help="print rules + index (SessionStart hook)")
    c.add_argument("--max-lines", type=int, default=150)
    c.set_defaults(f=cmd_context)
    s = sub.add_parser("search", help="ranked notes + linked neighbours")
    s.add_argument("query", nargs="+")
    s.add_argument("-k", type=int, default=8)
    s.add_argument("--json", action="store_true")
    s.set_defaults(f=cmd_search)
    n = sub.add_parser("new", help="create a note (refuses duplicates)")
    n.add_argument("title")
    n.add_argument("--type", default="concept")
    n.add_argument("--alias", action="append", default=[])
    n.add_argument("--desc")
    n.set_defaults(f=cmd_new)
    pr = sub.add_parser("propose", help="append a proposed update to a note")
    pr.add_argument("path")
    pr.add_argument("text")
    pr.set_defaults(f=cmd_propose)
    sub.add_parser("index", help="regenerate knowledge/index.md").set_defaults(f=cmd_index)
    sub.add_parser("check", help="validate notes").set_defaults(f=cmd_check)
    for name in ("enable", "disable"):
        t = sub.add_parser(name, help=f"{name} an optional search tier")
        t.add_argument("tier", choices=["embeddings", "graph"])
        t.set_defaults(f=cmd_toggle)
    i = sub.add_parser("ingest", help="convert documents into source notes (markitdown)")
    i.add_argument("files", nargs="+")
    i.set_defaults(f=cmd_ingest)
    h = sub.add_parser("harvest", help="mine session logs; --apply writes notes and opens a PR")
    h.add_argument("--apply", action="store_true")
    h.set_defaults(f=cmd_harvest)
    st = sub.add_parser("site", help="build a Quartz site (needs Node + git)")
    st.add_argument("--serve", action="store_true")
    st.set_defaults(f=cmd_site)
    a = p.parse_args(argv)
    a.f(a)
