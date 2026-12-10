"""Ingest: convert documents with markitdown into source notes (status: auto)."""
from pathlib import Path

from . import vault as V


def ingest(vault, paths):
    """Convert each file; returns list of (source note path, created: bool)."""
    from markitdown import MarkItDown  # opt-in dependency, fetched by the CLI through uv
    md = MarkItDown()
    out = []
    for p in map(Path, paths):
        title = p.stem
        dup = V.existing(V.load(vault), title)
        if dup:
            out.append((dup["path"], False))
            continue
        text = md.convert(str(p)).text_content
        first = next((l.strip("# ").strip() for l in text.splitlines() if l.strip()), "")
        meta = {"title": title, "type": "source", "aliases": [], "description": first[:150],
                "status": "auto", "sources": [p.name]}
        dst = Path(vault) / "sources" / f"{V.slug(title)}.md"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(V.dump(meta, text), encoding="utf-8")
        out.append((dst, True))
    return out
