# knowledge-graph

A Claude Code plugin that gives any git repo a self-improving knowledge base.

`kg init` creates `knowledge/`: linked markdown notes that agents read before a task and write back while they work. It is also an Obsidian vault, so you can open it and see the graph. Commit it, and your team and their agents share what everyone learned.

- **Zero setup by default.** Python standard library only: no API key, no server, no download, works offline.
- **Search that fits agents.** SQLite FTS5 with accent folding and weighted title/alias fields, plus the notes linked to each hit. Rebuilt from the files on every query, so never stale. Under 2 s on 1,000 notes.
- **Self-improving.** A session-start hook loads the index and the read/write rules. Agents save definitions, decisions, dead ends and corrections as they go. `kg harvest` mines past sessions.
- **Trust levels.** Notes are `verified`, `auto` or `stale`. Automation never rewrites a verified note; it appends a proposed update.

## Install

```
/plugin marketplace add DSestu/knowledge-graph
/plugin install knowledge-graph@knowledge-graph
```

Then, at the root of a repo: ask Claude to "set up the knowledge base", or run `kg init`.

## Commands

| Command | What it does |
|---|---|
| `kg init` | Create `knowledge/` (safe to re-run) |
| `kg search "<words>"` | Ranked notes + linked neighbours (`--json` for tools) |
| `kg new "Title" --type … --alias … --desc …` | New note; refuses duplicates by title or alias |
| `kg propose <note> "<text>"` | Append a proposed update (for verified notes) |
| `kg index` / `kg check` | Regenerate `index.md` / validate fields, links, no emails |
| `kg enable embeddings` | Add multilingual semantic search (fastembed, ~220 MB model, once) fused by RRF |
| `kg enable graph` | Re-rank with personalized PageRank over the wikilinks |
| `kg ingest <files…>` | PDF, DOCX, PPTX, XLSX, HTML → source notes via markitdown |
| `kg harvest [--apply]` | Candidates from this repo's Claude sessions; `--apply` writes notes with `claude -p` and opens a PR |
| `kg site [--serve]` | Quartz static site with graph view (needs Node 22+, npm, git) |

Optional tiers fetch their packages through [uv](https://docs.astral.sh/uv/) on first use.

## Scheduled harvest

Pick a host that has `claude`, `gh` and push access, then for example:

```
0 7 * * 1-5  cd /path/to/repo && kg harvest --apply
```

The PR is never merged automatically. A run is skipped while an earlier harvest PR is still open.

## Why this design

Lexical search plus links beats heavier options at this scale and needs no setup; embeddings are an opt-in fix for cross-language queries; LLM-built graph RAG costs ~500k tokens to index and does not help single-hop lookups. Details and sources: [docs/research/retrieval-report.md](docs/research/retrieval-report.md). Spec: [SPEC.md](SPEC.md).

## Develop

```
python3 -m unittest discover -s tests -v
claude plugin validate .
claude --plugin-dir .
```

MIT licence.
