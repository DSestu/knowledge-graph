# Agent memory / Obsidian MCP / Claude Code knowledge plugins: prior art for an in-repo `knowledge/` plugin

Data collected 2026-12-09 via GitHub API (stars, licence, latest release, last push) and READMEs/docs. Stars/dates are a snapshot.

## 1. What does each existing tool do (storage, retrieval, git sharing, install, licence, activity)?

### Takeaway
The field splits into (a) DB/graph-backed memory services (mem0, Zep/Graphiti, Cognee, claude-mem) that are not git-shareable, (b) markdown-first tools (basic-memory, claude-obsidian, Letta MemFS, Claude Code auto-memory, Cline memory bank, Kiro steering, AGENTS.md) and (c) generic markdown search engines (qmd, Smart Connections). Nothing found combines: in-repo, git-committed, Obsidian-compatible, team-shared, with verification status frontmatter, session-start index and lexical+link search.

### Cited Findings

**Markdown-first memory**
- **basic-memory** (Basic Machines): local-first plain Markdown on disk, "AI and humans write to the same files; sync keeps them in step", knowledge graph from observations + wikilinks, semantic search with optional cross-encoder reranking, optional paid Cloud (team workspaces: Cloud 2 members $19/mo, Pro 10, Business 25). Install `claude mcp add basic-memory -- uvx basic-memory mcp` or `uv tool install basic-memory`; has a Claude Code plugin (session briefings, pre-compaction checkpoints). Licence AGPL-3.0. 4,891 stars, v1.1.0 released 2026-12-06, pushed 2026-12-09. Team sharing is via their Cloud (rclone sync with "conflict resolution"), not git as the documented route; its notes live in a user-level project dir, not specifically in the repo. — [README](https://github.com/basicmachines-co/basic-memory), [repo API](https://github.com/basicmachines-co/basic-memory/releases)
- **claude-obsidian** (AgriciDaniel): Claude Code plugin + vault template implementing Karpathy's "LLM Wiki"; 15 skills + 3 agents; `inbox/` sources kept untouched; wiki of linked pages, indexes, maps of content; `wiki-lint` finds dead links, orphans, missing metadata, empty sections; writes are hash-checked transactions with a journal, and a conflict stops the write if the user edited the note during planning. Install `claude plugin marketplace add AgriciDaniel/claude-obsidian`. MIT, 17,055 stars, v3.1.0 on 2026-12-03. Aimed at personal second brain (vault), not a repo-embedded team knowledge folder. — [README](https://github.com/AgriciDaniel/claude-obsidian)
- **Karpathy "LLM Wiki" gist**: `index.md` (catalog, one-line summary per page, updated on every ingest; LLM reads index first, works "at moderate scale (~100 sources, ~hundreds of pages)" without embedding RAG), append-only `log.md` with greppable `## [date] ingest | title` prefix, periodic "Lint" pass for contradictions, stale claims superseded by newer sources, orphans, missing cross-refs. — [gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)
- **Letta Context Repositories / MemFS** (Letta Code): agent memory is a git repo of Markdown files with YAML frontmatter (description per file); files under `system/` are always loaded into the system prompt, folder tree + filenames shown as navigation signal; every change auto-committed with messages; subagents get isolated worktrees and merge back with git conflict resolution; no vector index by default (normal file search/read). On by default in Letta Code >= 0.15; shared repos require Letta cloud agents. Announced 2026-02-12. letta-code: Apache-2.0, 3,992 stars, v0.34.98 on 2026-12-08. — [Letta blog](https://www.letta.com/blog/context-repositories), [Letta docs MemFS](https://docs.letta.com/letta-code/memfs), search-result summary of docs (secondary), [letta-code repo](https://github.com/letta-ai/letta-code)
- **Letta server** (MemGPT lineage, memory blocks): Apache-2.0, 25,692 stars, last release 0.16.8 on 2026-05-14, last push 2026-10-18 (slower activity; energy moved to Letta Code). — [repo](https://github.com/letta-ai/letta)
- **Claude Code native memory**: CLAUDE.md (project/user/org, loaded every session, you write) vs auto memory (Claude writes; per-repository, shared across worktrees; stored under `~/.claude/projects/<project>/memory/`, so machine-local, not committed). `MEMORY.md` index loaded up to first 200 lines or 25KB; Claude Code nudges to "keep one line per entry, move detail into topic files, and merge or drop stale entries"; content over limit is dropped on next load. Docs state both are "context, not enforced configuration". Path-scoped rules in `.claude/rules/`. — [Claude Code memory docs](https://code.claude.com/docs/en/memory)
- **Anthropic API memory tool**: client-side file tool under `/memories`; Claude checks its memory directory before starting a task; your app executes operations on storage you control (files, DB, encrypted). Python/TS ship `BetaLocalFilesystemMemoryTool`. Announced with Sonnet 4.5 (public beta). — [docs](https://docs.claude.com/en/docs/agents-and-tools/tool-use/memory-tool), [Anthropic engineering post, 2025-09-29](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Cline Memory Bank**: methodology of structured markdown files (custom instructions in `.clinerules/memory-bank.md`; Cline "initialize memory bank") that make a stateless agent keep project context across sessions; convention only, no tooling/search. Cline: Apache-2.0, 72,149 stars, v4.1.28 on 2026-11-26. — [Cline docs](https://docs.cline.bot/features/memory-bank), [repo](https://github.com/cline/cline)
- **Kiro steering**: markdown files in `.kiro/steering/` (product.md, tech.md, structure.md, plus custom e.g. api-standards.md); YAML frontmatter `inclusion` modes (always / `fileMatch` with `fileMatchPattern` glob / manual); AGENTS.md also read but "do not support inclusion modes and are always included". — [Kiro docs](https://kiro.dev/docs/steering/)
- **AGENTS.md**: "a README for agents", "used by over 60k open-source projects"; supported by Codex, Jules, Aider, Zed, VS Code, Devin, Junie, etc. MIT, 25,932 stars, repo last pushed 2026-09-10. Static instructions, no write-back/verification model. — [agents.md](https://agents.md), [repo](https://github.com/agentsmd/agents.md)
- **Serena memories**: MCP coding toolkit (LSP-based semantic retrieval/editing) with a simple memory system for cross-session knowledge; README says users combine it with AGENTS.md and it can be disabled. Licence reported as NOASSERTION by GitHub API (check LICENSE); 32,085 stars, v2.1.0 on 2026-10-19. — [README](https://github.com/oraios/serena)

**DB / graph / service memory**
- **claude-mem** (thedotmack): hooks capture everything the agent does, compress with AI, inject relevant context into later sessions; memory lives in `~/.claude-mem` on the machine; cloud sync opt-in; install `npx claude-mem install` or `/plugin marketplace add thedotmack/claude-mem`; telemetry on by default (disable via `npx claude-mem telemetry disable`). Apache-2.0, 122,317 stars, v17.3.1 on 2026-12-08. Personal, machine-local, not repo-shared. (Storage engine details not extracted from README; I did not verify SQLite/Chroma.) — [README](https://github.com/thedotmack/claude-mem)
- **mem0 / OpenMemory**: memory layer for agents; library `pip install mem0ai`, self-hosted server (docker compose) and cloud; Apache-2.0, 70,268 stars, release v2.2.1 on 2026-09-25 (Python), ts-v3.3.1 same date. Vendor-reported "New Memory Algorithm (April 2026)": LoCoMo 71.4 -> 92.5, LongMemEval 67.8 -> 94.4 at ~7K tokens. I did not fetch OpenMemory MCP specifics. — [README](https://github.com/mem0ai/mem0)
- **Zep / Graphiti**: temporal knowledge-graph framework; reference MCP and REST servers are "not production deployments", README warns they have no authentication; needs Neo4j/FalkorDB/Neptune; Apache-2.0, 33,427 stars, mcp-v1.1.5 on 2026-11-24, core v0.32.1 on 2026-11-24. — [README](https://github.com/getzep/graphiti)
- **Cognee**: open-source AI memory platform (graph + vector, local GLiNER extraction possible with no LLM key), plugins and MCP, Python 3.10-3.14; Apache-2.0, 33,903 stars, v1.6.12 on 2026-12-04. — [README](https://github.com/topoteretes/cognee)

**Search engines / Obsidian integrations**
- **qmd** (Tobi Lutke): local markdown search CLI: BM25 + vector + LLM query expansion + reranking via RRF, all local with node-llama-cpp GGUF models; collections of folders; MCP server (`qmd mcp`) and Claude Code plugin (`claude plugin marketplace add tobi/qmd`); `npm i -g @tobilu/qmd` / `npx`. MIT, 31,958 stars, v2.9.0 on 2026-11-18. Heavy (local models), no link graph awareness stated. — [README](https://github.com/tobi/qmd)
- **Smart Connections** (Obsidian plugin): local embeddings surface semantically related notes; source-available "Smart Plugins License" (restricts competing general-purpose Obsidian offerings; GitHub shows NOASSERTION); 5,597 stars, v4.7.2 on 2026-08-06. Requires Obsidian app (GUI), not agent-in-repo. — [README](https://github.com/brianpetro/obsidian-smart-connections)
- **mcp-obsidian** (MarkusPfundstein): MCP over the Obsidian Local REST API plugin; `uvx mcp-obsidian` with API key/host/port; MIT; 4,572 stars; last push 2026-08-31; no GitHub releases. Needs Obsidian running. — [README](https://github.com/MarkusPfundstein/mcp-obsidian)
- **obsidian-mcp-server** (cyanheads): 14 tools/3 resources, read/search/surgical edit of notes, tags, frontmatter via Local REST API plugin; `npx -y obsidian-mcp-server`; Apache-2.0; 727 stars; v3.9.0 on 2026-11-11. — [README](https://github.com/cyanheads/obsidian-mcp-server)
- **Obsidian Local REST API** (coddingtonbear): REST plus (now) built-in MCP server for a vault; MIT; 3,267 stars; 5.6.0 on 2026-11-27. — [repo](https://github.com/coddingtonbear/obsidian-local-rest-api)
- **llms.txt**: proposal for a website `/llms.txt` markdown index for LLMs; Apache-2.0 repo 2,727 stars; 0.0.7 on 2026-09-24. Web-oriented, not a repo knowledge store. — [repo](https://github.com/AnswerDotAI/llms-txt)
- **Aider**: conventions via `CONVENTIONS.md` read into chat and AGENTS.md compat listed above; Apache-2.0, 50,410 stars, last release v0.86.0 on 2025-08-09 (stale cadence). Convention-file detail not independently fetched. — [repo](https://github.com/Aider-AI/aider)
- Other claude plugins surfaced by search (not verified in depth): obsidian-pkm "Vault PKM" (~20 MCP tools, semantic search, graph traversal), Knowlery, cairn (markdown memory vault with ingest/query/lint; repo URL I guessed 404'd, so unverified), kepano obsidian-skills (syntax only). — [search-derived listing](https://github.com/AgriciDaniel/claude-obsidian) and secondary: [zby commonplace review](https://zby.github.io/commonplace/agent-memory-systems/reviews/claude-obsidian/)

### Inferences
- Closest prior art by shape: Letta MemFS (git+markdown+frontmatter+always-loaded `system/` dir) but it is agent-private/cloud-shared and not Obsidian-compatible by design; Kiro steering (frontmatter-driven loading, committed to repo) but static and IDE-bound; claude-obsidian (Obsidian + Claude plugin + lint) but vault-centric and personal.
- Licence matters for reuse: basic-memory is AGPL (do not embed code in a permissive plugin; interoperating via file format is fine); qmd MIT, claude-obsidian MIT, mem0/Graphiti/Cognee/Letta/claude-mem Apache-2.0.
- qmd is a plausible optional backend for the search step (MIT, MCP, markdown collections) but its local LLM models make it heavy; a lexical + wikilink-expansion default would be lighter and zero-install.

### Gaps
- Cursor memories/rules: docs.cursor.com fetch returned an unrelated site; no verified current status of Cursor memories (I recall they were removed or changed, unverified).
- claude-mem storage engine and retrieval internals, OpenMemory MCP specifics, Zep Cloud (non-Graphiti) not verified.
- Aider conventions and llms.txt adoption numbers not verified beyond repo metadata.
- Letta MemFS docs page was only seen via search-result summary; blog is primary.

## 2. Which use committed in-repo markdown as source of truth, and how do they handle staleness, dedup, verification, team conflicts?

### Takeaway
Committed-markdown tools (Kiro, Cline bank, AGENTS.md, CLAUDE.md) treat staleness as a human problem; the agent-managed ones (Letta, claude-obsidian, Karpathy wiki, Claude auto-memory) rely on LLM "lint/consolidate" passes. No tool found has an explicit per-note verified/auto/stale status.

### Cited Findings
- Staleness/dedup in Claude auto-memory: index size cap plus a reminder to "merge or drop stale entries" — [docs](https://code.claude.com/docs/en/memory). Auto-memory is machine-local so there is no team conflict story; docs position CLAUDE.md for team-shared instructions.
- Karpathy wiki: lint pass for contradictions, superseded stale claims, orphans; contradictions noted at ingest time — [gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)
- claude-obsidian: content-hash plus journaled transaction; stops the write when a human edited the note mid-plan (concurrent human/agent edit protection, single machine); lint for dead links/orphans/missing metadata — [README](https://github.com/AgriciDaniel/claude-obsidian)
- Letta: git history for every memory change; worktree-per-subagent and git merge for conflicts — [blog](https://www.letta.com/blog/context-repositories)
- basic-memory: sync with conflict resolution is a Cloud (rclone) feature; local mode files are plain markdown — [README](https://github.com/basicmachines-co/basic-memory)
- Kiro: inclusion modes in frontmatter are the only relevance mechanism; no staleness model — [docs](https://kiro.dev/docs/steering/)
- Anthropic: "timestamps can be a proxy for relevance"; Claude Code's hybrid approach avoids "stale indexing" by using glob/grep just-in-time — [Anthropic post](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

### Inferences
- Plain git merge conflicts on markdown are the de facto team-conflict mechanism; nobody documents conventions to keep them rare (one-fact-per-file, append-only sections, stable IDs).
- A `status: verified|auto|stale` field with human-verified promotion, plus lint that flags `auto` notes older than N days or whose referenced code paths changed, appears unclaimed.

### Gaps
- Did not find a documented approach for dedup beyond LLM lint; did not test any tool.

## 3. Evidence on what works for agent memory

### Takeaway
Best public evidence favours simple file tools plus agentic search over specialised memory stores, but the evidence is vendor-authored and from a single benchmark (LoCoMo) that Letta itself calls weakly meaningful; mem0 reports far higher numbers on the same benchmark with its own algorithm.

### Cited Findings
- Letta (2025-08-12): agent on gpt-4o-mini storing conversation histories in files scored 74.0% on LoCoMo, vs Mem0's reported 68.5% for its best graph variant; reason: models are trained on filesystem tool use, and iterative agent-generated queries beat single-hop retrieval; Letta concludes memory benchmarks "may not be very meaningful" and memory is "more about how agents manage context than the exact retrieval mechanism" — [Letta blog](https://www.letta.com/blog/benchmarking-ai-agent-memory)
- Counter-claim: mem0 README (April 2026 algorithm) reports LoCoMo 92.5 and LongMemEval 94.4 at ~7K tokens, up from 71.4/67.8 — vendor self-report, not independently verified — [mem0 README](https://github.com/mem0ai/mem0)
- Anthropic (2025-09-29): just-in-time retrieval via lightweight identifiers; progressive disclosure ("file sizes suggest complexity; naming conventions hint at purpose; timestamps can be a proxy for relevance"); structured note-taking (NOTES.md) gives "persistent memory with minimal overhead"; hybrid strategy: CLAUDE.md loaded up front plus grep/glob JIT; "smallest set of high-signal tokens" — [Anthropic engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Anthropic memory tool docs: "Memory supports just-in-time context retrieval", agent reads memory dir before tasks — [docs](https://docs.claude.com/en/docs/agents-and-tools/tool-use/memory-tool)
- Claude Code docs caveat: CLAUDE.md and auto memory are context, not enforced configuration, so a rules file asking agents to read/write is advisory (hooks would enforce) — [docs](https://code.claude.com/docs/en/memory)
- Cline publishes a post titled "Why Cline Doesn't Index Your Codebase" (only title seen in fetch; argument not read) — [Cline blog](https://cline.bot)
- Karpathy: index.md works at "~100 sources, ~hundreds of pages" without embedding RAG — [gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)

### Inferences
- A small always-loaded index (<200 lines / 25KB if sharing a budget with auto-memory) plus grep/read on demand matches both Anthropic's guidance and Letta's result; vector search is optional at repo-knowledge scale.
- Link expansion (follow `[[wikilinks]]` from lexical hits) is cheap graph-like retrieval that mirrors "progressive disclosure"; no source benchmarks it specifically.

### Gaps
- No independent benchmark of repo-committed knowledge vs memory services on coding tasks was found.
- Letta post only tests conversational QA (LoCoMo), not codebase knowledge.

## 4. Gaps this plugin could own

### Takeaway
Plausible unclaimed niche: repo-native, git-shared, Obsidian-compatible team knowledge with trust metadata, enforced read/write-back, and light zero-dependency retrieval.

### Cited Findings (basis for the gaps)
- Claude auto-memory is machine-local under `~/.claude/projects/` — [docs](https://code.claude.com/docs/en/memory)
- claude-mem keeps memory in `~/.claude-mem`, cloud sync opt-in — [README](https://github.com/thedotmack/claude-mem)
- basic-memory team sharing = paid Cloud; AGPL — [README](https://github.com/basicmachines-co/basic-memory)
- Letta shared repos need cloud agents — [Letta docs summary](https://docs.letta.com/letta-code/memfs)
- Obsidian MCP servers require a running Obsidian + REST plugin + API key — [mcp-obsidian](https://github.com/MarkusPfundstein/mcp-obsidian)
- Graphiti MCP server: no auth, not production — [README](https://github.com/getzep/graphiti)
- AGENTS.md/Kiro steering are static, always-in or glob-triggered; no write-back protocol — [agents.md](https://agents.md), [Kiro](https://kiro.dev/docs/steering/)

### Inferences (candidate differentiators)
1. Team-shared via plain git in the repo (PR review of knowledge changes), where others are personal/machine-local or paid cloud.
2. Trust model in frontmatter: `status: verified|auto|stale`, with auto -> verified via human PR approval and staleness lint; none of the surveyed tools has this.
3. Obsidian-compatible without Obsidian running (no REST plugin); wikilinks as the graph, works headless in CI.
4. Enforced read-before/write-back via SessionStart hook + rules file, since CLAUDE.md-style rules are advisory.
5. Zero-infra search (lexical + wikilink expansion), with qmd (MIT) as optional upgrade rather than mandatory local LLMs.
6. Harvest of past Claude session logs into `auto` notes: Letta's /init does this for Claude Code/Codex histories (per its blog), so not unique but unusual in plugins; claude-obsidian ingests sources, markitdown ingest not seen in surveyed tools (not exhaustively checked).
7. Team-edit conflict hygiene (one-fact-per-file, stable IDs, merge driver for index) is unaddressed in docs.

Risks: crowded space (claude-obsidian 17k stars, claude-mem 122k); index file collides with auto-memory 200-line budget if loaded at same time; auto-written notes risk poisoning shared knowledge without review gates.

### Gaps
- No user research on whether teams commit auto-written notes; no data on merge-conflict frequency.
