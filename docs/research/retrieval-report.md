# Ship SQLite FTS5 plus wikilinks first

**Recommendation: v1 should be a stdlib-only SQLite FTS5 index with accent folding, frontmatter-weighted columns and capped one-hop wikilink expansion, backed by a small always-loaded index note. Embeddings come later as an opt-in. Graph-RAG indexers are not worth it at this scale.** This keeps install friction at zero: no API key, no server, no downloads, works offline. Queries run in well under 2 s (about 0.3 to 3 ms per query in a local synthetic test; one run, so indicative only). The main reasons are that coding agents already do well with grep-style search, and that the staleness problem of any index disappears if you rebuild from the markdown files. The real weakness is cross-language and paraphrase misses (French query, English note). Fix that first with bilingual `aliases` written at note-save time and by letting the agent retry with FR and EN terms. Add local embeddings only if you measure misses. No published benchmark covers a wikilinked markdown vault, so every number below comes from adjacent corpora and should be validated on a small query set of your own.

## The recommended path in six steps

1. **v1 default: FTS5 + wikilink hop.** Python stdlib `sqlite3`, `unicode61 remove_diacritics 2`, columns title / aliases / tags / description / body with weights roughly 10/8/5/3/1. Return top-k hits, then list one-hop neighbours as title + description lines only, capped at 5 to 10. Do not inline neighbour bodies.
2. **Always-loaded index.** A short `index.md` catalog (one line per note), loaded at session start via hook. Karpathy's LLM-wiki pattern works at "~100 sources, ~hundreds of pages" without embeddings ([gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)).
3. **Feature-detect FTS5, fall back to pure Python.** Some Python builds lack FTS5. Check by creating an in-memory FTS5 table. Fall back to a stdlib BM25 over a dict (not measured, likely fine at this size).
4. **Opt-in upgrade A: local embeddings + RRF.** Static model2vec for English, a multilingual model for FR+EN. Store vectors as a gitignored cache with per-file hash invalidation.
5. **Opt-in upgrade B: qmd as an external backend.** MIT, already ships an MCP server and Claude Code plugin, but pulls Node, Bun and about 2 GB of models.
6. **Skip graph-RAG.** Revisit only for a corpus with weak human-authored links and a real multi-hop need.

## Why lexical-first wins here

Claude Code's own team reports that plain glob and grep driven by the model beat the vector approaches they tried (local vector DBs, recursive model indexing), citing stale indexes and permission complexity ([Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny)). Augment found that for SWE-bench tasks "grep and find were sufficient" and that embeddings become essential "for larger codebases, less structured content, or more complex retrieval tasks" ([jxnl.co](https://jxnl.co/writing/2025/09/11/why-grep-beat-embeddings-in-our-swe-bench-agent-lessons-from-augment/)). The evidence is not one-sided. Cursor measured **12.5% higher answer accuracy** with semantic search added to grep, on its own benchmark ([Cursor](https://cursor.com/blog/semsearch)). An August 2026 preprint found semantic search at 65.2% against 46.2% for a subagent-based agentic search on repo QA ([arXiv](https://arxiv.org/abs/2608.01507)). Letta's file-based agent beat Mem0 on LoCoMo (74.0% vs 68.5%), and Letta itself calls the benchmark weakly meaningful ([Letta](https://www.letta.com/blog/benchmarking-ai-agent-memory)).

The honest reading: grep wins on simplicity and freshness; semantic helps at scale and on conceptual queries. Those code results transfer only partly to prose notes, which paraphrase more. But tens to low thousands of notes sit far below the scale where those benefits show, and everyone who ships semantic search also ships grep.

FTS5 gives you what raw grep lacks (ranking, column weights, snippets, phrase and prefix queries) while rebuilding from files keeps grep's freshness. In the local test, 1k docs indexed in 0.2 s and 10k docs in about 2.7 s, so a full rebuild at 1k notes fits the budget and larger vaults should index by mtime or hash ([SQLite FTS5 docs](https://www.sqlite.org/fts5.html) for the options used). Escape FTS5 syntax characters in agent queries (untested, but bare hyphens and punctuation are a known error source).

## Wikilinks are cheap graph retrieval, if capped

Bounded one-hop expansion from lexical seeds is what the research supports. SAGE seeds with a baseline retriever, expands first-hop neighbours and filters them, gaining +5.7 recall on OTT-QA and +8.5 on STaRK, and warns that overly dense graphs add spurious neighbours ([arXiv](https://arxiv.org/abs/2602.16964)). ARK, a tool-using retriever with only global lexical search plus one-hop exploration, reaches 59.1% average Hit@1 on STaRK, which is architecturally "grep + follow links" ([arXiv](https://arxiv.org/abs/2601.13969)). SPRIG shows a no-LLM, CPU-only graph with personalized PageRank beating BM25 on multi-hop recall but not clearly beating a BM25+dense RRF baseline, and hub pruning cut query time 16 to 28% with negligible recall loss ([arXiv](https://arxiv.org/html/2602.23372)).

Two design rules follow. First, damp or skip hub notes, because one practitioner report says 1-hop expansion helped theme queries but hurt name lookups when hubs link to everything ([engraph](https://github.com/jsynowiec/engraph), anecdotal, not read in full). Second, show neighbours as title+description lines so the agent opens them itself, which keeps token cost bounded. Plain one-hop is enough for v1. No source shows PageRank beating it on human-written links. Human links should be cleaner than LLM-extracted ones, but that is untested.

## Local embeddings: real gains, real friction

A static embedding alone does not beat BM25. Model2Vec's own table puts BM25 at 41.3 versus 37.7 for its blink-8M static model on BEIR-15 ([results](https://github.com/MinishLab/model2vec/blob/main/results/README.md)). So embeddings earn their place as a hybrid complement, not a replacement. In hybrid, evidence is strong: Anthropic's contextual retrieval cut the top-20 failure rate from 5.7% (embeddings) to 2.9% with BM25 added, and 1.9% with reranking, though the reranker was a cloud API and gains on tiny corpora are unmeasured ([Anthropic](https://www.anthropic.com/research/contextual-retrieval)). Elastic found RRF lifted NDCG@10 by 18% over BM25 alone, with k=60 as the paper default ([Elastic](https://www.elastic.co/search-labs/blog/improving-information-retrieval-elastic-stack-hybrid)).

The language mix decides the model. BM25 collapses cross-lingually; translating documents helps BM25 far more than dense models ([arXiv](https://arxiv.org/html/2511.19324v1)). On one French-document, English-query setup, BM25 scored nDCG@10 0.15, dense 0.52 and hybrid 0.54 ([arXiv](https://arxiv.org/pdf/2609.01316), single paper). Same-language queries are fine for BM25, so cross-language misses are the case embeddings fix.

Install cost splits into tiers, from the PyPI and Hugging Face metadata the research read:

| Tier | Footprint | Fit |
|---|---|---|
| model2vec + potion-base-8M | ~4 MB wheels + 30 MB model, MIT, no torch | English only; only model small enough to bundle |
| model2vec + potion-multilingual-128M | 512 MB model, MIT | FR+EN, but large download |
| fastembed + multilingual-e5-small | ~25 MB wheels + 118 to 470 MB model, MIT | Best quality tier without torch |
| sentence-transformers / txtai | torch wheels 127 to 539 MB | Rejected |

Two practical notes. fastembed's default cache is a temp dir, so point it at `${CLAUDE_PLUGIN_DATA}` or `~/.cache` ([fastembed](https://github.com/qdrant/fastembed)). And onnxruntime dropped Intel Mac wheels from 1.24, a cross-platform trap ([Basic Memory docs](https://www.mintlify.com/basicmachines-co/basic-memory/advanced/semantic-search), via search summary). Brute-force vector search over a numpy matrix is fast enough at this size (my reasoning, not a benchmark), which avoids sqlite-vec's pre-v1 status ([PyPI](https://pypi.org/pypi/sqlite-vec/json)) and extension-loading problems on macOS system SQLite. Keep vectors uncommitted: binary diffs, merge conflicts, and model-version coupling. Skip rerankers by default: the multilingual fastembed reranker is CC-BY-NC ([Qdrant](https://qdrant.tech/documentation/fastembed/fastembed-rerankers/)), and the small English one fails French.

## Graph-RAG indexers fail the install constraints

Every LLM-extraction system (GraphRAG, LightRAG, Cognee, Graphiti) needs an LLM call per chunk at index time. GraphRAG-Bench measured about 475k to 655k indexing tokens for LightRAG and MS-GraphRAG on one corpus, against 178k for HippoRAG ([arXiv](https://arxiv.org/html/2506.05690v3)). LightRAG recommends Qwen3-30B-class models as a local minimum ([README](https://github.com/HKUDS/LightRAG)). Graphiti needs a graph database and warns that small local models produce schema failures ([README](https://github.com/getzep/graphiti)). That breaks "no key, offline, minimal install".

Quality does not compensate at this scale. Independent studies find basic RAG matches or beats GraphRAG on simple fact retrieval, with GraphRAG winning on multi-hop and summarization ([GraphRAG-Bench](https://arxiv.org/html/2506.05690v3)); GraphRAG used about 9,770 retrieved tokens versus 3,631 for plain RAG ([Han et al.](https://arxiv.org/html/2502.11371v2)). A curated vault asked "where is X / what did we decide about Y" is the single-hop regime. The one idea worth borrowing is Graphiti's temporal handling, which a notes-based approximation covers without an LLM: `valid_from` and `superseded_by` frontmatter, with retrieval demoting superseded notes (untested).

## Existing tools: reuse the ideas, not the code

Nothing surveyed combines in-repo, git-committed, Obsidian-compatible, team-shared notes with trust metadata and lexical+link search. Closest by shape is Letta's MemFS (git repo of markdown with frontmatter descriptions and an always-loaded `system/` folder), but shared repos need Letta cloud agents ([Letta](https://www.letta.com/blog/context-repositories)).

| Tool | Licence | Use for this plugin |
|---|---|---|
| qmd | MIT | Optional hybrid backend over MCP; heavy (Node, Bun, ~2 GB models) |
| claude-obsidian | MIT | Copy ideas: lint for dead links/orphans, hash-checked writes |
| Karpathy LLM-wiki gist | n/a | Copy: index.md, append-only log, lint pass |
| basic-memory | AGPL-3.0 | Interoperate via file format only; do not embed code in a permissive plugin |
| claude-mem, mem0, Cognee, Graphiti | Apache-2.0 | Machine-local or server-based; not git-shared |
| Smart Connections | source-available | Needs Obsidian GUI; not usable headless |
| Obsidian MCP servers | MIT / Apache-2.0 | Need Obsidian running plus REST plugin and API key |

Sources: [basic-memory](https://github.com/basicmachines-co/basic-memory), [claude-obsidian](https://github.com/AgriciDaniel/claude-obsidian), [qmd](https://github.com/tobi/qmd), [claude-mem](https://github.com/thedotmack/claude-mem), [mcp-obsidian](https://github.com/MarkusPfundstein/mcp-obsidian). Star counts and dates are a 2026-12-09 snapshot in the research notes.

The unclaimed niche is therefore the plugin's differentiator, and it is mostly not retrieval: team sharing through plain git and PR review, a `status: verified|auto|stale` trust field, enforced read-before and write-back via hooks (CLAUDE.md rules are advisory, per the [Claude Code docs](https://code.claude.com/docs/en/memory)), a lint pass, and conflict hygiene such as one fact per note. No surveyed tool documents these. Risks: a crowded space, auto-written notes poisoning shared knowledge without review gates, and an index file competing with the 200-line auto-memory budget.

## Staged path and what to verify

**Stage v1 (default, zero install).**
1. Python stdlib FTS5 index, built lazily at query time by comparing file mtime/hash against a gitignored cache.
2. Frontmatter schema: `description`, `aliases` (EN and FR), `tags`, `status`, optional `superseded_by`.
3. Search output: ranked hits with snippet, plus one-hop neighbour title lines (capped, hubs damped).
4. Skill/rule telling the agent to search with 2 to 4 reformulations in both languages. This query reformulation is the cheapest recall lever; ARK and Claude Code both rely on the agent iterating ([arXiv](https://arxiv.org/abs/2601.13969)).
5. Write-time guidance: fill `description` and `aliases` when saving. This is the model-free analogue of Anthropic's contextual retrieval and of docT5query document expansion, which beat BM25 on 11 of 18 BEIR datasets ([BEIR](https://ar5iv.labs.arxiv.org/html/2104.08663)).

**Stage v2 (opt-in, `pip install` extra).** Add model2vec or fastembed embeddings, fuse with BM25 via RRF (k=60), keep the index in `${CLAUDE_PLUGIN_DATA}`, degrade to BM25 while the model downloads. Choose multilingual-e5-small for FR+EN; remember its `query:`/`passage:` prefixes (convention not verified in the research).

**Stage v3 (opt-in).** Document `qmd` as a drop-in backend for users who accept Node and local models. Consider a trigram table for identifier-like substring search (3-character minimum).

**Not measured, so test before shipping.** FTS5 availability on official macOS, Windows, Homebrew and uv-managed Pythons (no authoritative answer found). Query-time latency for fastembed on CPU (no sourced figure). The effect of aliases and link expansion on a real vault. Whether `uvx` or Node exist on the user's machine (no guarantee found). Build a 30 to 50 query test set from real agent questions, in both languages, before choosing any upgrade.

## Conclusion

The research reframes the question. Retrieval is the commodity part, and the cheapest effective version (lexical ranking, one-hop links, an agent that retries) is also the one that best fits the install constraints. The risks that decide whether the plugin is trusted sit elsewhere: stale notes, unreviewed auto-written content, and merge conflicts, none of which any surveyed tool handles.

Embeddings are a fix for one specific failure (cross-language and paraphrase misses), so trigger them by evidence from the test set rather than by default. If French/English mismatch turns out to be rare, with same-language queries and bilingual aliases, v1 may never need them. The 2026 counter-evidence (Cursor, the SWE-QA preprint) says that at larger scale it will.
