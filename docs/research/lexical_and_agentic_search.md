# Lexical retrieval, agentic grep search, and link-graph expansion for coding-agent markdown knowledge bases

(Research date 2026-12-09. Several secondary sources were used where a primary source could not be fetched; each is marked.)

## 1. What have Anthropic/Claude Code, Cursor, Cline, Augment, Sourcegraph and others said or measured about agentic grep vs vector RAG?

### Takeaway
Claude Code, Cline and Augment's SWE-bench agent reported that model-driven grep/glob/read beat vector RAG for code, mostly citing staleness, indexing complexity and security rather than published benchmarks. Cursor (Nov 2025) and one Aug 2026 academic study measured the opposite for large codebases or QA-style questions, so the honest summary is "grep wins on simplicity and freshness, semantic helps at scale and on conceptual queries; everyone who ships semantic also ships grep."

### Cited Findings
- Claude Code, Latent Space podcast with Boris Cherny and Cat Wu, May 2025: summaries state Claude Code's "agentic search" is plain glob and grep, tried against local vector DBs, recursive model-based indexing and other approaches, and won. Episode page: [Latent Space](https://www.latent.space/p/claude-code). I fetched the transcript but did not locate the exact RAG sentence in it; the claim comes from the Pragmatic Engineer summary below.
- Pragmatic Engineer, "Building Claude Code with Boris Cherny" (Mar 4, 2026), summary point 3: "Claude Code's 'agentic search' is really just glob and grep, and it outperformed RAG. The team tried several approaches... local vector databases, recursive model-based indexing, and other fancy approaches. All had downsides (stale indexes, permission complexity). Plain glob and grep, driven by the model, beat everything." The approach was inspired by how Instagram engineers searched code when Meta's click-to-definition was broken. — [Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny)
- A Feb 2026 post by Cherny on X is reported (only via secondary write-ups; original not located) to say early Claude Code used RAG with a local vector DB, but agentic search was generally better and simpler, with fewer security, privacy, staleness and reliability problems. — [zenn.dev (Japanese, secondary)](https://zenn.dev/knowledgesense/articles/d015f1b810c05a)
- Evidence quality: one secondary source reports Cherny said internal benchmarks existed but the judgment was largely "feel." — [OfficeChai (secondary)](https://officechai.com/ai/claude-researcher-explains-how-agentic-search-performed-better-than-rag-for-code-generation/)
- Cline, "Why Cline Doesn't Index Your Codebase (And Why That's a Good Thing)", Nick Baumann, May 27, 2025: argues (1) chunking tears apart code logic, (2) indexes decay as code changes and need a continuous freshness pipeline, (3) security/IP concerns from third-party indexing. — [Cline blog](https://cline.bot/blog/why-cline-doesnt-index-your-codebase-and-why-thats-a-good-thing). A search summary says the post concedes RAG can save tokens and that Cline's approach is costly; Baumann on HN said they still do "retrieval" (structured, via file tree, AST parsing and ripgrep) and had tried embeddings first. — [HN thread mirror](https://brianlovin.com/hn/44106944) (secondary; not fully read)
- Augment (via former founding engineer Colin Flaherty, talk hosted by Jason Liu, Sep 11, 2025): their SWE-bench Verified agent topped the leaderboard; "We explored adding various embedding-based retrieval tools, but found that for SWE-bench tasks this was not the bottleneck - grep and find were sufficient." Embeddings "become essential for larger codebases, less structured content, or more complex retrieval tasks." — [jxnl.co write-up](https://jxnl.co/writing/2025/09/11/why-grep-beat-embeddings-in-our-swe-bench-agent-lessons-from-augment/)
- Cursor, "Improving agent with semantic search" (Nov 6, 2025): own embedding model plus index; semantic search gives on average 12.5% higher answer accuracy (6.5%-23.5% by model) on Cursor Context Bench; A/B test: +0.3% code retention (+2.6% on codebases with 1,000+ files), +2.2% dissatisfied follow-ups when semantic search is unavailable. Cursor says it works best combined with grep. Internal benchmark, not independently replicated. — [Cursor blog](https://cursor.com/blog/semsearch)
- Independent check, AI Engineer Europe 2026 (Kuba Rogut, turbopuffer): windowed grep/reads vs added semantic search showed roughly similar aggregate recall on 50 tasks, with some decreases when semantic was added; he also notes the Cherny exchange does not prove semantic retrieval is unsuitable for every agent. — [ai.engineer talk](https://ai.engineer/talks/zKk7sDMGDEQ-benchmarking-semantic-code-retrieval-on-claude), [second talk](https://ai.engineer/talks/UM6sFg_jdlE-rag-is-dead-right-kuba-rogut) (read via search summary only)
- Counter-evidence, arXiv 2608.01507 (submitted Aug 2, 2026, under review): on SWE-QA (repo QA), semantic search answered 65.2% correctly vs 46.2% for "deep agentic search" (planner delegating grep exploration to a subagent), at under half the cost; 41.8% of the agentic failures were silent planner-to-subagent hand-off errors. Caveat: tests a subagent architecture, not plain main-agent grep. — [arXiv](https://arxiv.org/abs/2608.01507)
- Sourcegraph's comparison page describes embeddings as approximate and Augment as using a persistent semantic index; vendor-positioned (Sourcegraph built Zoekt, trigram search). — [Sourcegraph](https://sourcegraph.com/resources/context-compare) (via search snippet only)
- Aider: I did not retrieve a primary source (Aider uses a tree-sitter repo map, not embeddings, from my background knowledge, unverified here).

### Inferences
- Those results are for source code, which has high-signal identifiers; a markdown knowledge base of prose notes has more paraphrase and is closer to Augment's "less structured content" caveat, so the code-based grep wins transfer only partly. For tens to low thousands of notes the staleness/indexing arguments (no index to sync) still apply fully.
- An index built from files at query time (FTS5 rebuilt or mtime-incremental) gets the freshness benefit of grep while giving ranking that raw grep lacks.

### Gaps
- No published controlled benchmark of grep-vs-embeddings on a markdown/Obsidian-style note corpus.
- Original Cherny X post and exact Latent Space sentence not directly verified; Aider's and Sourcegraph Amp's retrieval design not verified.

## 2. BM25 vs dense vs hybrid on small/technical corpora, and where BM25 fails

### Takeaway
BM25 is a strong zero-shot baseline (BEIR) and hybrid BM25+dense plus rerank is best in Anthropic's own tests; BM25 fails predictably on vocabulary mismatch and collapses cross-lingually (French queries vs English docs or vice versa).

### Cited Findings
- BEIR (Thakur et al., 2021, 18 datasets, 10 systems): "BM25 is a robust baseline and re-ranking and late-interaction based models on average achieve the best zero-shot performances, however, at high computational costs"; dense and sparse retrieval "often underperform other approaches"; the paper also names the lexical gap (only docs containing query keywords are retrieved, bag-of-words). — [BEIR paper (ar5iv)](https://ar5iv.labs.arxiv.org/html/2104.08663)
- BEIR reproducibility follow-up: early dense retrievers were worse than BM25 overall zero-shot. — [Resources for Brewing BEIR](https://arxiv.org/html/2306.07471v1). Per-dataset nDCG@10 numbers not extracted (gap).
- Anthropic, Contextual Retrieval (Sep 2024): top-20 failed-retrieval rate 5.7% (embeddings) to 3.7% (contextual embeddings) to 2.9% (contextual embeddings + contextual BM25), 1.9% with reranking (49% and 67% reductions); averaged over their own datasets. Shows BM25 adds measurable value alongside embeddings. — [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval)
- Cross-lingual: Goworek et al. 2025 find lexical matching largely ineffective cross-lingually, and translating documents helps BM25 much more than dense models. — [arXiv 2511.19324](https://arxiv.org/html/2511.19324v1)
- CLIRudit (French-English academic retrieval, 2025): BM25/SPLADE++ with zero-shot document translation by GPT-4o-mini were competitive with many dense multilingual models. — [arXiv 2504.16264](https://arxiv.org/pdf/2504.16264v2)
- MIDR (arXiv 2609.01316), French docs with English queries: raw BM25 nDCG@10 0.1532, dense 0.5192, hybrid 0.5448 (single paper, specific setup). — [arXiv 2609.01316](https://arxiv.org/pdf/2609.01316)
- "Know When to Fuse" studies non-English (French legal) hybrid BM25+dense retrieval (COLING 2025); I did not read its numbers. — [arXiv 2409.01357](https://arxiv.org/html/2409.01357v1)
- Arguments in section 1: grep-style "struggles with conceptual questions" (secondary commentary, [ahkarimi blog](https://ahkarimi.github.io/blog/2026/rag-failed-in-production/)).

### Inferences
- A mixed French/English knowledge base will suffer a hard failure mode only when the query and the note are in different languages; same-language queries are fine. Mitigations in section 5 (aliases in both languages, LLM-side query translation) target exactly this.

### Gaps
- No benchmark found of BM25 on tiny (<5k doc) technical note corpora specifically; BEIR's small sets (NFCorpus 3.6k docs, SciFact) exist but I did not pull their BM25 numbers.

## 3. SQLite FTS5 practicalities and pure-Python BM25 libraries

### Takeaway
FTS5 gives BM25 ranking, column weights, snippets, diacritic folding and substring search from the stdlib `sqlite3` module with sub-millisecond queries at 10k docs; the only real risk is some Python builds lacking FTS5, so feature-detect and fall back.

### Cited Findings
- `bm25()` returns lower (more negative) values for better matches, so `ORDER BY bm25(t)` ascending; column weights are passed as extra args. — [SQLite FTS5 docs](https://www.sqlite.org/fts5.html)
- `unicode61` tokenizer option `remove_diacritics` takes 0, 1 (default) or 2; with 1 or 2 Latin diacritics are removed (2 also handles single codepoints carrying multiple diacritics). `tokenchars '-_'` can keep hyphen/underscore in tokens. `porter` wraps another tokenizer, e.g. `'porter unicode61 remove_diacritics 1'`; the porter stemmer is English-only. — [SQLite FTS5 docs](https://www.sqlite.org/fts5.html)
- `trigram` tokenizer: substring matching; options `case_sensitive` (default 0) and `remove_diacritics` (default 0); indexed LIKE/GLOB supported unless remove_diacritics is set; substrings under 3 characters do not match via the index (docs note). — [SQLite FTS5 docs](https://www.sqlite.org/fts5.html)
- FTS5 is enabled by `SQLITE_ENABLE_FTS5` at compile time (default in amalgamation configure script but "might change"); availability depends on how the host Python's SQLite was built, and `import sqlite3` does not prove it. Check with `PRAGMA compile_options` or by creating an in-memory FTS5 table. — [SQLite FTS5 docs](https://www.sqlite.org/fts5.html); [guide](https://androidexperto.com/sqlite-fts5-vs-whoosh-when-pure-python-search-is-the-better-choice/) (secondary)
- My local measurement (this session, Python 3.14.10, SQLite 3.54.0, Linux, synthetic 400-word docs, 3 columns, `bm25(t,10,5,1)`, top-10): unicode61 remove_diacritics 2: index 1k docs 0.23 s, 10k docs 2.73 s, query 0.3 ms / 0.6 ms; porter+unicode61: 0.18 s / 2.20 s, 0.2 / 0.5 ms; trigram: 0.31 s / 2.88 s, 0.5 / 3.2 ms. Synthetic random vocabulary, single machine; indicative only. FTS5 was compiled in (`ENABLE_FTS5`).
- rank_bm25 0.2.2: only dependency numpy, wheel 8.6 KB, last released Feb 2022; scans all docs per query. — [PyPI JSON](https://pypi.org/pypi/rank-bm25/json)
- bm25s 0.3.17 (Nov 27, 2026): wheel 76 KB, core dependency numpy, scipy needed for indexing extra, optional PyStemmer/numba; paper claims up to 500x faster than rank_bm25 via eager sparse scoring (author benchmarks on BEIR, e.g. ArguAna 574 vs 2 queries/s). — [PyPI JSON](https://pypi.org/pypi/bm25s/json), [bm25s paper](https://arxiv.org/abs/2407.03618) (via search summary)

### Inferences
- At 1k-10k notes a pure-Python BM25 over an in-memory dict (stdlib only) would likely also be under 2 s; FTS5 is preferable because it is C-speed, persistable, and gives phrase/prefix/NEAR/snippet for free. Not measured here for pure Python.
- Rebuilding a 10k-note FTS5 index costs ~3 s on my machine, so index incrementally by mtime/hash or rebuild only for the small-corpus case; at 1k notes a full rebuild at 0.2 s fits the <2 s budget.

### Gaps
- Not verified: which official macOS/Windows/Homebrew/Debian/uv-managed Python builds include FTS5 (search found no authoritative answer). Test needed on target platforms. Trigram LIKE/GLOB 2-char limitation and the `bm25` weight argument order should be re-checked in a unit test.

## 4. Evidence that following explicit links (wikilinks, backlinks, 1-hop, PPR) improves multi-hop retrieval, and its cost

### Takeaway
Graph expansion helps multi-hop and thematic queries in published work (HippoRAG, SAGE) but adds noise on name/entity lookups and on dense or high-degree nodes; no controlled benchmark exists for Obsidian-style wikilink vaults.

### Cited Findings
- HippoRAG (2024): extract query entities, run Personalized PageRank over a knowledge graph; reports gains of ~3 and ~20 points over RAG baselines on MuSiQue and 2WikiMultiHopQA, and online retrieval 10-30x cheaper and 6-13x faster than iterative retrieval such as IRCoT. Author-reported. Its KG is LLM-built, not human-authored links. — [HippoRAG arXiv 2405.14831](https://arxiv.org/html/2405.14831v3)
- HippoRAG 2 ("From RAG to Memory"): builds on PPR with deeper passage integration and online LLM use. — [arXiv 2502.14802](https://arxiv.org/html/2502.14802)
- SAGE (Feb 2026): seed k chunks with a baseline retriever, expand first-hop neighbors, then filter neighbors with dense+sparse retrieval; recall +5.7 (OTT-QA) and +8.5 (STaRK); finds overly dense graphs add spurious neighbors, overly sparse hinder multi-hop. — [arXiv 2602.16964](https://arxiv.org/abs/2602.16964)
- ARK (Jan 2026): tool-using KG retriever with only global lexical search plus one-hop neighborhood exploration, composing into multi-hop; reports 59.1% avg Hit@1 on STaRK, adapts to language-heavy vs relation-heavy queries. This is architecturally what "grep + follow links" is. — [arXiv 2601.13969](https://arxiv.org/abs/2601.13969)
- A May 2026 paper notes k-hop subgraphs grow quickly even at k=3-4 and dense embeddings struggle on multi-hop compositional queries. — [arXiv 2605.23753](https://arxiv.org/abs/2605.23753)
- Practitioner telemetry (anecdotal, via search summary of an Obsidian-vault tool): 1-hop wikilink expansion helped theme queries, hurt name/tool lookups because hub notes link to everything. — [engraph](https://github.com/jsynowiec/engraph); related pipelines cap neighbors at 40 and rerank (pkmrag, [PyPI](https://pypi.org/project/pkmrag/)). Not read in full.
- LangChain reports an evidence graph helps agent memory accuracy but for simple lookups a no-memory agent was as accurate and faster. — [LangChain blog](https://langchain.com/blog/building-agent-memory-openwiki-graphs) (snippet only)
- Token cost: no source gives a per-hop number for notes; cost is neighbors x note size (or title/summary only). Cline concedes agentic exploration is token-expensive; Pragmatic Engineer/other commentary note grep loops cost latency and tokens (see section 1).

### Inferences
- Cheap design supported by the evidence: return top-k lexical hits, then append 1-hop neighbors as title+description lines only (not bodies), capped (e.g. 5-10) and down-weighted for high-degree hubs; let the agent open neighbors itself. This copies ARK/SAGE's bounded one-hop expansion and avoids the hub-noise failure.
- Human-authored wikilinks are higher precision than LLM-extracted KG edges, so the HippoRAG gains are an upper bound on method value, not a measurement for this setup.
- Personalized PageRank over a few-thousand-node link graph is cheap in pure Python (power iteration), but no evidence shows it beats plain 1-hop for notes.

### Gaps
- No controlled evaluation of wikilink/backlink expansion on a markdown note vault; no measured token cost per hop. Would need an internal eval.

## 5. Model-free mitigations for lexical weaknesses

### Takeaway
Cheap mitigations: diacritic folding and optional stemming in the tokenizer, `aliases`/`tags`/`description` frontmatter indexed as heavily weighted columns, and (the biggest lever) letting the agent reformulate queries itself (synonyms, translations, several searches).

### Cited Findings
- FTS5 `unicode61 remove_diacritics 1|2` folds accents (e.g. French "é" to "e"), case folding included; `porter` stemming is English only. — [SQLite FTS5 docs](https://www.sqlite.org/fts5.html)
- bm25s supports optional PyStemmer stemming (PyStemmer is a multi-language Snowball wrapper including French; stated from background knowledge, not verified). — [PyPI](https://pypi.org/pypi/bm25s/json)
- Document-side expansion is what rescues BM25 vocabulary: in BEIR, docT5query (adds keywords to documents) beat BM25 on 11/18 datasets, while learned term weighting did not generalize. This supports "put synonyms/aliases into the document" as the model-free analog. — [BEIR paper](https://ar5iv.labs.arxiv.org/html/2104.08663)
- Anthropic Contextual Retrieval prepends LLM-written context to chunks before BM25 indexing (50-100 tokens), giving gains in combination with embeddings; the write-time analog for notes is the agent writing a good `description`/`aliases` when saving a note. — [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval)
- Translating documents helps BM25 cross-lingually far more than dense models (see section 2), supporting bilingual aliases or an LLM-translated query. — [arXiv 2511.19324](https://arxiv.org/html/2511.19324v1)
- Agent-driven query expansion: the agent in Claude Code/Cline issues multiple grep/glob calls and reformulates (agentic search itself); ARK shows an LLM alternating global lexical search and neighborhood exploration without retrieval training. — [Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny), [arXiv 2601.13969](https://arxiv.org/abs/2601.13969)

### Inferences
- Recommended zero-dependency stack: FTS5 with `unicode61 remove_diacritics 2` (optionally a second trigram table for substring/identifier search, noting the 3-char minimum), columns title/aliases/tags/description/body with weights like 10/8/5/3/1, a documented convention that the agent searches with 2-4 reformulations including FR and EN terms, and write-time guidance to fill `aliases`.
- Use OR-joined, quoted tokens and escape FTS5 syntax characters in agent queries (FTS5 query syntax errors on bare punctuation/hyphens); not sourced, test needed.

### Gaps
- No measurements of how much frontmatter aliases improve recall on markdown notes, or of agent query-reformulation recall gains on small corpora.
