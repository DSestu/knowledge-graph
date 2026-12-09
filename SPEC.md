# Spec: knowledge-graph plugin — V1

## Objective

A public Claude Code plugin. Running `kg init` in any git repo creates `knowledge/`: a self-improving knowledge base that is also an Obsidian vault. Agents read it before a task and write back what they learn during the task. Teams share it through git like any other file.

Users: anyone who installs the plugin, and their teammates through the repo.

Success: a fresh install plus `kg init` works with zero setup (Python stdlib only, no API key, no server, no download, offline). Search answers in under 2 s on 1,000 notes. Opening `knowledge/` in Obsidian shows a graph.

## Capability map

| Module id | Responsibility | Depends on |
|---|---|---|
| vault | Note schema, frontmatter parsing, wikilinks, `init`, `new`, `index`, `check` | — |
| loop | Plugin manifest, SessionStart hook (index + rules into context), skill | vault |
| search | FTS5 + 1-hop wikilink expansion (default); BM25 fallback | vault |
| tiers | Opt-in `embeddings` (fastembed + RRF) and `graph` (personalized PageRank over wikilinks) | search |
| ingest | `kg ingest <file>`: markitdown → source note; agent extracts entity notes | vault |
| harvest | `kg harvest`: Claude session logs → candidate JSON; `--apply` runs `claude -p` on a branch and opens a PR | vault, search |
| site | `kg site`: Quartz static site with graph view, built from `knowledge/` | vault |

Build order: vault → loop, search → tiers → ingest → harvest → site.

## Tech stack

- Python ≥ 3.10, standard library only for the default path (`sqlite3` with FTS5, `json`, `re`).
- Opt-in, fetched on demand through `uv run --with …`: `fastembed` (embeddings), `markitdown[all]` (ingest).
- Opt-in, user-installed: `claude` CLI and `gh` (harvest `--apply`), Node + git (site).

## Commands

```
Test:      python3 -m unittest discover -s tests -v
Validate:  claude plugin validate .
Try it:    claude --plugin-dir .   then, in a repo:  kg init
```

`kg` subcommands: `init`, `context`, `search <query>`, `new <title>`, `index`, `check`, `enable|disable <embeddings|graph>`, `ingest <file>…`, `harvest [--apply]`, `site [--serve]`.

## Project structure

```
.claude-plugin/plugin.json        plugin manifest
.claude-plugin/marketplace.json   lets users `/plugin marketplace add DSestu/knowledge-graph`
bin/kg                            CLI entry (on the Bash PATH while the plugin is enabled)
kg/                               Python package: vault, search, tiers, ingest, harvest, site, cli
hooks/hooks.json                  SessionStart → `kg context`
skills/kg/SKILL.md                how agents read, write, ingest, harvest
templates/                        files copied by `kg init`
tests/                            unittest suite
docs/research/                    retrieval research behind the design
```

## Vault format (what `kg init` creates)

```
knowledge/
  .obsidian/app.json      wikilinks on, new notes in knowledge/notes
  .kg.json                committed config: enabled tiers, last harvest time
  .gitignore              ignores .cache/
  README.md               the format, for humans and agents
  index.md                generated: one line per note (title, aliases, description)
  notes/<Title>.md        one note per concept, decision, how-to, dead end, preference
  sources/<Title>.md      converted documents (ingest)
```

Note frontmatter (flat YAML subset: scalars and `[a, b]` lists):

```yaml
---
title: Trial
type: concept            # concept | decision | howto | dead-end | preference | source
aliases: [essai, free trial]
description: One line an agent can read instead of opening the note.
status: auto             # verified | auto | stale
verified: 2026-12-09     # date a human checked it (verified only)
sources: [docs/billing.md]
superseded_by: ""        # title of the note that replaces this one
---
```

Edges are `[[wikilinks]]` in the body. The filename is the title, so Obsidian resolves links.

## Code style

```python
def neighbours(hits, graph, cap=8):
    """1-hop links of the hits, hubs damped, capped."""
    ...
```

Small modules, plain functions, no classes unless state needs one. Comment only the why.

## Testing strategy

`unittest` (stdlib), in `tests/`. One test file per module. Each test builds a temporary vault. No network in tests: optional tiers are tested through their pure functions (RRF, PageRank) and a fake embedder.

## Boundaries

- Always: keep the default path stdlib-only; run the test suite before a commit; rebuild search from the files so it is never stale.
- Always: a `verified` note is never rewritten by automation; automation appends `## Proposed update (<date>)`.
- Ask first: adding a required dependency; changing the note schema; harvest auto-merging anything.
- Never: write emails or personal names into notes (`kg check` fails on emails); commit `.cache/`; harvest from claude-mem `sensitive`/`security_*` records.

## Success criteria

1. `kg init` in an empty git repo creates the vault above; running it twice changes nothing.
2. `knowledge/` opens in Obsidian and its wikilinks show in the graph view.
3. A new Claude session in that repo gets the index and the read/write rules in context (SessionStart hook).
4. `kg search` finds a note by an accent-free alias ("resume" → "Résumé"), lists 1-hop neighbours as title + description lines, and runs in < 2 s on 1,000 notes.
5. `kg new` refuses a title or alias that already exists and points at the existing note.
6. `kg check` fails on a missing field, a bad status, a broken wikilink, or an email.
7. `kg enable embeddings` / `graph` change ranking; with them off, no extra package is imported.
8. `kg ingest file.pdf` writes `knowledge/sources/<name>.md` with `type: source`, `status: auto`.
9. `kg harvest` prints candidate JSON from this repo's Claude session logs since the last harvest.
10. `kg site` builds a Quartz site from `knowledge/` (needs Node and git).

## Out of scope (deferred)

- Central or cross-repo vault: one vault per repo was chosen.
- Hosted service, graph database, MCP server: the CLI on PATH covers agents; add an MCP server only if non-Claude-Code clients need it.
- LLM-extracted graph RAG (GraphRAG, LightRAG): costly to index, no gain on single-hop lookups; the graph tier uses the human-written wikilinks.
- Rerankers: the multilingual one is CC-BY-NC.
- Scheduling harvest for the user: the README gives a cron line; the host is the user's choice.

## Open questions

- Repo owner and visibility: assumed `DSestu/knowledge-graph`, public, MIT. Creating it is a publish step, so it waits for David.
- FTS5 availability on official macOS and Windows Pythons: unverified; the BM25 fallback covers it.
