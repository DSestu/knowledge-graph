---
name: kg
description: "Repo knowledge base in knowledge/ (Obsidian vault of linked notes). Use to set it up (`kg init`), to look up what the project already knows before a task, to save what you learned (definitions, decisions, where things live, dead ends, user corrections), to ingest documents (PDF, DOCX, PPTX, XLSX, HTML) into it, to harvest knowledge from past Claude sessions, or to publish it as a site. Triggers: 'knowledge base', 'kg', 'remember this for the team', 'what do we know about', 'ingest this doc', 'harvest'."
---

# Knowledge base (`kg`)

`kg` is on PATH while this plugin is enabled. If it is not, run `python3 "${CLAUDE_PLUGIN_ROOT}/bin/kg"`. Every command works from anywhere inside the repo.

## Set up

1. Run `kg init` at the repo root. It creates `knowledge/` (notes, index, README, Obsidian config) and changes nothing on a second run.
2. Tell the user: open `knowledge/` in Obsidian ("Open folder as vault") to see the graph; commit `knowledge/` to share it.

## Read before a task

1. `kg search "<topic words>"`. Retry once with synonyms or the other language if the vault mixes languages.
2. Open the top notes and the linked notes that look relevant. Trust `verified` over `auto`; treat `stale` as history.

## Write back during the task

Save in the same turn you learn it. Worth saving: a definition, a decision and its reason, where something lives, a command or approach that failed and the fix, a correction or preference the user stated.

1. `kg new "Title" --type concept|decision|howto|dead-end|preference --alias "other name" --desc "one line"`.
   - Add an alias in each language the team uses: search finds aliases, not translations.
   - If it prints `exists: <path>`, update that note instead.
2. Write the body: the fact, dated if it can change ("as of 2026-12"), where it comes from, and `[[links]]` to related notes. Link generously but only to notes that exist or that you create now.
3. A `status: verified` note is never rewritten: `kg propose "<path>" "<what changed and why>"`.
4. `kg index`, then `kg check`; fix every problem it lists.

Never write email addresses or names of customers or private people.

## Ingest documents

1. `kg ingest <files…>` converts them with markitdown into `knowledge/sources/<name>.md` (`type: source`). It fetches markitdown through `uv` if needed.
2. Read each source note and write concept/decision notes with `kg new`, each linking `[[<source title>]]`. Check existing notes with `kg search` first.

## Better search (opt-in)

- `kg enable embeddings`: adds multilingual semantic search fused with keyword search. First search downloads a ~220 MB model once.
- `kg enable graph`: re-ranks with personalized PageRank over the wikilinks.
- `kg disable <tier>` turns either off. Settings live in `knowledge/.kg.json` (committed).

## Harvest past sessions

1. `kg harvest` prints candidates (user corrections, failed tool calls) from this repo's Claude Code logs since the last harvest. Judge them like the write-back rules above.
2. `kg harvest --apply` does it unattended: a temporary worktree, `claude -p` writes up to 10 `auto` notes, then branch, commit, push and a PR (never merged automatically). Needs `git`, `claude`, `gh` and a remote. Ask the user before running it.

## Publish as a site

`kg site --serve` builds a Quartz site with a graph view (needs Node 22+ and git). Ask before deploying it anywhere.
