"""Vault: note files, frontmatter, wikilinks, init, new, index, check."""
import datetime
import json
import os
import re
import shutil
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
STATUSES = {"verified", "auto", "stale"}
REQUIRED = ("title", "type", "status")
WIKILINK = re.compile(r"\[\[([^\]|#^]+)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*[a-zA-Z]")
BAD_FILENAME = re.compile(r'[\\/:*?"<>|#^\[\]]')


def find_vault(start="."):
    """The knowledge/ folder of the repo containing `start`, or None."""
    p = Path(start).resolve()
    for d in (p, *p.parents):
        if (d / "knowledge" / ".kg.json").exists():
            return d / "knowledge"
        if (d / ".git").exists():
            break
    return None


def parse_value(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
    return v.strip("'\"")


def parse(text):
    """(frontmatter dict, body). Flat YAML subset: `key: value`, `key: [a, b]`, `- item` lists."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta, key = {}, None
    for line in text[3:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.lstrip().startswith("- ") and key:
            if not isinstance(meta.get(key), list):
                meta[key] = []
            meta[key].append(parse_value(line.lstrip()[2:]))
            continue
        if ":" in line:
            key, _, v = line.partition(":")
            key = key.strip()
            v = re.sub(r"\s+#.*$", "", v)  # trailing comment
            meta[key] = parse_value(v) if v.strip() else []
    return meta, text[end + 4:].lstrip("\n")


def dump(meta, body):
    lines = ["---"]
    for k, v in meta.items():
        lines.append(f"{k}: [{', '.join(v)}]" if isinstance(v, list) else f"{k}: {v}")
    return "\n".join(lines) + "\n---\n\n" + body


def as_list(v):
    return v if isinstance(v, list) else ([v] if v else [])


def links(body):
    return [m.group(1).strip().split("/")[-1] for m in WIKILINK.finditer(body)]


def note_files(vault):
    for p in sorted(Path(vault).rglob("*.md")):
        rel = p.relative_to(vault)
        if any(part.startswith(".") for part in rel.parts) or rel.name in ("index.md", "README.md"):
            continue
        yield p


def load(vault):
    """All notes as dicts: path, stem, title, aliases, description, type, status, body, links."""
    notes = []
    for p in note_files(vault):
        meta, body = parse(p.read_text(encoding="utf-8"))
        notes.append({
            "path": p, "stem": p.stem, "meta": meta, "body": body,
            "title": meta.get("title") or p.stem,
            "aliases": as_list(meta.get("aliases")),
            "tags": as_list(meta.get("tags")),
            "description": meta.get("description") or "",
            "type": meta.get("type") or "",
            "status": meta.get("status") or "",
            "links": links(body),
        })
    return notes


def graph(notes):
    """stem(lower) -> set of linked stems, both directions (links + backlinks)."""
    by_stem = {n["stem"].lower(): n for n in notes}
    adj = {s: set() for s in by_stem}
    for n in notes:
        a = n["stem"].lower()
        for target in n["links"]:
            b = target.lower()
            if b in by_stem and b != a:
                adj[a].add(b)
                adj[b].add(a)
    return by_stem, adj


def config(vault):
    return json.loads((Path(vault) / ".kg.json").read_text())


def save_config(vault, cfg):
    (Path(vault) / ".kg.json").write_text(json.dumps(cfg, indent=2) + "\n")


def init(root="."):
    """Create knowledge/ from templates. Idempotent: never overwrites an existing file."""
    vault = Path(root).resolve() / "knowledge"
    created = []
    for src in sorted(TEMPLATES.rglob("*")):
        if src.is_dir():
            continue
        # templates store dotfiles as `dot_x` so plugin packaging never drops them
        rel = Path(*[("." + p[4:]) if p.startswith("dot_") else p
                     for p in src.relative_to(TEMPLATES).parts])
        dst = vault / rel
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        created.append(str(dst.relative_to(vault.parent)))
    (vault / "notes").mkdir(exist_ok=True)
    if not (vault / "index.md").exists():
        write_index(vault)
        created.append("knowledge/index.md")
    return created


def slug(title):
    return re.sub(r"\s+", " ", BAD_FILENAME.sub(" ", title)).strip(" .-") or "untitled"


def existing(notes, *names):
    """First note whose title, stem or alias matches one of `names` (case-insensitive)."""
    wanted = {n.lower() for n in names if n}
    for n in notes:
        if wanted & {x.lower() for x in [n["title"], n["stem"], *n["aliases"]]}:
            return n
    return None


def new(vault, title, type_="concept", aliases=(), description="", folder="notes", body=""):
    """Create a note; refuse a duplicate title/alias. Returns (path, created: bool)."""
    dup = existing(load(vault), title, *aliases)
    if dup:
        return dup["path"], False
    path = Path(vault) / folder / f"{slug(title)}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = {"title": title, "type": type_, "aliases": list(aliases), "description": description,
            "status": "auto", "sources": []}
    path.write_text(dump(meta, body or f"# {title}\n\n"), encoding="utf-8")
    return path, True


def propose(path, text):
    """Append a proposed update instead of rewriting a note (the rule for verified notes)."""
    p = Path(path)
    today = datetime.date.today().isoformat()
    with p.open("a", encoding="utf-8") as f:
        f.write(f"\n\n## Proposed update ({today})\n\n{text.strip()}\n")


def index_lines(notes):
    out = []
    for n in sorted(notes, key=lambda n: (n["type"], n["title"].lower())):
        aka = f" (aka {', '.join(n['aliases'])})" if n["aliases"] else ""
        flag = "" if n["status"] == "verified" else f" `{n['status'] or '?'}`"
        desc = f": {n['description']}" if n["description"] else ""
        out.append(f"- [[{n['stem']}]]{aka}{flag}{desc}")
    return out


def write_index(vault):
    notes = load(vault)
    text = ("# Index\n\nGenerated by `kg index`. One line per note; open a note or run `kg search`.\n\n"
            + "\n".join(index_lines(notes)) + "\n")
    (Path(vault) / "index.md").write_text(text, encoding="utf-8")
    return len(notes)


def check(vault):
    """List of problems: missing fields, bad status, broken links, emails, duplicate titles."""
    notes = load(vault)
    stems = {n["stem"].lower() for n in notes}
    problems, seen = [], {}
    for n in notes:
        rel = n["path"].relative_to(vault)
        for f in REQUIRED:
            if not n["meta"].get(f):
                problems.append(f"{rel}: missing `{f}`")
        if n["status"] and n["status"] not in STATUSES:
            problems.append(f"{rel}: status `{n['status']}` not in {sorted(STATUSES)}")
        for target in n["links"]:
            if target.lower() not in stems:
                problems.append(f"{rel}: broken link [[{target}]]")
        if EMAIL.search(n["path"].read_text(encoding="utf-8")):
            problems.append(f"{rel}: contains an email address")
        key = n["title"].lower()
        if key in seen:
            problems.append(f"{rel}: duplicate title of {seen[key]}")
        seen[key] = rel
    return problems
