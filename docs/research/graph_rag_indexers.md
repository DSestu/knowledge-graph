# Graph-RAG indexers and fit for a small, hand-linked markdown knowledge base used by coding agents

Research date: 2026-12-09. Several claims below were relayed through search-result summaries rather than read in full on the primary page; those are flagged. Numbers marked "(vendor)" are self-reported by the project or paper authors.

## 1. How each system works, dependencies, licence, maturity

### Takeaway
All LLM-extraction graph-RAG systems need an LLM call per chunk at indexing time. Only LightRAG and Cognee (and nano-graphrag, MIT) run with embedded or file-based storage and no server; Graphiti needs a graph DB and warns that small or local models break its structured output. None is a drop-in for a few thousand notes without an LLM or embedding model.

### Cited Findings
- Microsoft GraphRAG: standard indexing uses an LLM for all reasoning tasks (entity/relation extraction, community summaries). Docs estimate graph extraction is about 75% of indexing cost. A "FastGraphRAG" mode swaps some LLM steps for NLP methods; it is "much cheaper" but the graph is "quite a bit noisier" — [GraphRAG indexing methods docs](https://microsoft.github.io/graphrag/index/methods/)
- GraphRAG licence MIT. A third-party catalog lists v3.1.0 dated 2026-05-28; the README calls the code "a demonstration and not an officially supported Microsoft offering". Release dates were not checked against GitHub directly (unverified) — [catalog via search summary](https://www.microsoft.com/en-us/research/blog/moving-to-graphrag-1-0-streamlining-ergonomics-for-developers-and-users/) (GraphRAG 1.0 post confirms PyPI/GitHub availability only)
- LazyGraphRAG (Microsoft Research blog, Nov 2024): defers LLM use to query time. Uses NLP noun-phrase graph and a "relevance test budget" as the single cost/quality knob. Microsoft's June 2025 editor's note says it was folded into Microsoft Discovery and Azure Local; I found no confirmation it ships in the open-source library — [LazyGraphRAG blog](https://www.microsoft.com/en-us/research/blog/lazygraphrag/); [GraphRAG project page](https://www.microsoft.com/en-us/research/project/graphrag/)
- DRIFT search is Microsoft's earlier hybrid of local and global search, used as a comparison baseline in the LazyGraphRAG post — [LazyGraphRAG blog](https://www.microsoft.com/en-us/research/blog/lazygraphrag/)
- LightRAG (HKUDS): MIT licence. Dual-layer KG plus vector index, one LLM extraction call per chunk, incremental updates without a full rebuild. Defaults are in-memory/file-persisted stores "suitable only for small-scale testing"; production recommends PostgreSQL, alternatives Neo4j/Memgraph/Milvus/Qdrant. `env.example` works with local file storage and needs no database. Default config needs an OpenAI key; for local models README says Qwen3-30B-A3B-Instruct is "a reasonable minimum" for extraction. Server binds 0.0.0.0 with auth off by default — [LightRAG README](https://github.com/HKUDS/LightRAG)
- nano-graphrag (gusye1234): MIT, about 1,100 lines, pip-installable, a hackable GraphRAG reimplementation. Not read in primary form; description from listings — [PyPI](https://pypi.org/project/nano-graphrag/0.0.8.1); [README mirror](https://raw.githubusercontent.com/gusye1234/nano-graphrag/main/readme.md)
- HippoRAG / HippoRAG 2 (ICML 2025): OpenIE triple extraction by LLM, synonym edges via embeddings, Personalized PageRank over a graph of phrase nodes plus passage nodes; HippoRAG 2 adds passage nodes, query-to-triple linking and an LLM triple filter at query time. Paper setup used Llama-3.3-70B-Instruct on four H100s and NV-Embed-v2 (7B) — [HippoRAG 2 paper](https://arxiv.org/html/2502.14802)
- Graphiti (Zep): Apache-2.0. Temporal context graph (entities, facts with validity windows, episodes). Requires Neo4j 5.26 / FalkorDB / Neptune or an embedded option, and defaults to OpenAI (needs `OPENAI_API_KEY`). Ollama, vLLM, llama.cpp supported via OpenAI-compatible endpoints, but README warns that smaller or local models can give "incorrect output schemas and ingestion failures". Collects anonymous telemetry — [Graphiti README](https://github.com/getzep/graphiti)
- Cognee: Apache-2.0 per third-party reviews; defaults to embedded Kuzu (graph), LanceDB (vector), SQLite; Ollama supported through an extra. Star-count figures conflict across blogs (about 7k vs about 28k). Primary repo not read — [Cognee + Ollama guide](https://dev.to/chinmay_bhosale_9ceed796b/cognee-with-ollama-3pp8); [review](https://dev.to/andrew-ooo/cognee-review-open-source-ai-memory-for-agents-3a1e)
- Others (KAG, PathRAG, fast-graphrag, KET-RAG, RAPTOR, KGP): evaluated as baselines in GraphRAG-Bench with construction costs (see section 2) — [GraphRAG-Bench paper](https://arxiv.org/html/2506.05690v3)

### Inferences
- For a plugin with "minimal install friction, no API key, offline", the only candidates that avoid a server are LightRAG (file storage), nano-graphrag and Cognee (Kuzu/LanceDB), and each still needs an LLM plus embedder at index time.
- Graphiti is aimed at conversational episode streams, not static linked notes, and has the heaviest infra footprint.

### Gaps
- No primary-source check of Cognee licence, current version, or extraction cost; none for KAG, PathRAG, fast-graphrag licences or maturity; nano-graphrag stars/last release not verified.

## 2. Indexing cost (tokens, dollars, time)

### Takeaway
Full GraphRAG is the expensive outlier (Microsoft's own docs warn about it). LazyGraphRAG claims vector-RAG indexing cost. Measured on one small corpus, LLM-extraction indexers burn roughly 250k–650k tokens versus about 115k for RAPTOR and 90k for KGP, with HippoRAG about 178k.

### Cited Findings
- LazyGraphRAG: "data indexing costs are identical to vector RAG and 0.1% of the costs of full GraphRAG" (vendor); about 700x lower query cost than GraphRAG Global Search for comparable global-query quality (vendor) — [LazyGraphRAG blog](https://www.microsoft.com/en-us/research/blog/lazygraphrag/)
- A secondary source quotes about $1,544 vs $1.45 per million tokens for GraphRAG vs vector RAG indexing on an AP News benchmark; not found in the Microsoft post as retrieved, so unverified — [DEV Community post](https://dev.to/saurabh_naik_b213f3bbeafe/graphrag-vs-vector-rag-when-the-knowledge-graph-pays-for-itself-3386)
- One anecdote of a $33,000 GraphRAG indexing run in early 2024; single practitioner account, unverified — [Medium](https://medium.com/graph-praxis/the-graphrag-cost-cliff-how-33-000-became-33-in-eighteen-months-be1b0fbe37e4)
- Independent measurement (GraphRAG-Bench Table 10, one corpus, indexing phase): MS-GraphRAG 654,673 tokens / 292 s; LightRAG 474,172 tokens / 710 s; Fast-GraphRAG 251,817 / 282 s; HippoRAG 177,961 / 77 s; HippoRAG2 329,993 / 97 s; KGP 89,215 / 32 s; RAPTOR 115,541 / 135 s; KET-RAG 517,551 / 350 s; Lazy-GraphRAG 591,150 / 254 s. The paper's "Lazy-GraphRAG" here is a re-implementation and used ~591k tokens, so it does not reproduce the "near-vector-RAG" indexing claim — [GraphRAG-Bench v3](https://arxiv.org/html/2506.05690v3)
- HippoRAG 2 paper has an appendix comparing tokens, indexing time, per-query time and GPU memory on the MuSiQue corpus (11k docs) with Llama-3.3-70B; the table values did not extract, so numbers not captured — [HippoRAG 2 Appendix F](https://arxiv.org/html/2502.14802)
- LightRAG claims to avoid rebuilding the index on updates and to need under 100 tokens and one API call for retrieval versus hundreds of community summaries in GraphRAG (paper claim, relayed through an alphaxiv summary; vendor) — [LightRAG arXiv](https://arxiv.org/abs/2410.05779v3); [alphaxiv](https://alphaxiv.org/abs/2410.05779v3)
- GraphRAG docs: each gleaning pass doubles extraction cost; mitigation is small model, no gleanings, cache — [best-practices page via search](https://www.mintlify.com/microsoft/graphrag/guides/best-practices)

### Inferences
- Corpus size in GraphRAG-Bench Table 10 is not captured in my notes, so tokens-per-1M-corpus-tokens cannot be derived; relative ordering is the usable signal.
- For a 5,000-note vault (say 2–5M tokens), LLM extraction is a one-time cost in the low-to-mid hundreds of dollars on a frontier model, a few dollars on a mini-class model, but incremental re-extraction on every edit matters more than the first build. This is my estimate, not a sourced figure.

### Gaps
- No sourced dollar-per-million-token figure for LightRAG, nano-graphrag, HippoRAG, Cognee or Graphiti. The $1,544 figure lacks a primary-page citation.

## 3. Benchmarks: where graph RAG wins, ties, or loses

### Takeaway
Independent evaluations agree: graph RAG helps on multi-hop and global/summarization queries and loses or ties on simple fact retrieval, at higher latency and token cost. Gains over a strong hybrid (BM25+dense) baseline are modest; HippoRAG 2 is the one graph method that reports no loss on simple QA.

### Cited Findings
- "RAG vs. GraphRAG" (Han et al., arXiv Feb 2025, v3 Mar 2026): RAG better on single-hop and detail queries (NQ, NovelQA detail); Community-GraphRAG (Local) best on HotpotQA and MultiHop-RAG; Integration of both gives best results (e.g. Llama 3.1-70B on MultiHop-RAG: Selection +1.1%, Integration +6.4% over best single method) — [paper](https://arxiv.org/html/2502.11371v2)
- Same paper, cost: retrieved tokens 3,631 (RAG) vs 9,770 (GraphRAG) vs 13,401 (Integration); performance 65.8 / 71.2 / 77.6. Only 65.8% and 65.5% of answer entities exist in the extracted KG for HotpotQA and NQ — [paper](https://arxiv.org/html/2502.11371v2)
- Citation of Han et al. by GraphRAG-Bench: GraphRAG got 13.4% lower accuracy than vanilla RAG on Natural Questions, 16.6% drop on time-sensitive queries; Zhou et al. reported +4.5% on HotpotQA multi-hop with 2.3x latency — [GraphRAG-Bench](https://arxiv.org/html/2506.05690v3)
- GraphRAG-Bench (Xiang et al., ICLR 2026): basic RAG matches or beats GraphRAG on simple fact retrieval; GraphRAG excels at complex reasoning, contextual summarization and creative generation; benefit grows with question complexity (HippoRAG evidence recall 87.9–90.9% on level 2–3 novel questions) — [paper](https://arxiv.org/html/2506.05690v3)
- HippoRAG 2 (authors, vendor): beats NV-Embed-v2 on associative multi-hop (about +7 points F1 average on associative tasks per abstract summary), with no deterioration on factual or sense-making tasks. Exact table values not captured (extraction empty) — [paper](https://arxiv.org/html/2502.14802); [ICML](https://icml.cc/virtual/2025/poster/45585)
- Same paper: large embedding models beat older structure-augmented methods (RAPTOR, GraphRAG, LightRAG) on simple QA with lower cost — [paper](https://arxiv.org/html/2502.14802)
- LightRAG paper reports wins over NaiveRAG, HyDE, GraphRAG on UltraDomain subsets via LLM-judge win rates (vendor; LLM-judge). GraphRAG-Bench criticises existing datasets for weak graph structure — [LightRAG README](https://github.com/HKUDS/LightRAG); [GraphRAG-Bench](https://arxiv.org/html/2506.05690v3)
- Graphiti/Zep: up to 18.5% accuracy gain and 90% latency cut on LongMemEval, 94.8% vs 93.4% (MemGPT) on DMR (vendor) — [Zep paper](https://arxiv.org/html/2501.13956)

### Inferences
- Wins concentrate on multi-hop, cross-document synthesis. A small curated vault queried by agents with mostly "what does note X say / where is Y" questions looks like the single-hop regime where plain or hybrid retrieval ties.
- Most favourable numbers (LightRAG, Zep, HippoRAG 2, LazyGraphRAG) are authors' own, often with LLM-judges.

### Gaps
- No head-to-head of LazyGraphRAG vs hybrid BM25+dense from an independent party. No benchmark on notes-style corpora of 10–5000 docs.

## 4. Can explicit wikilinks replace LLM extraction (link expansion / PPR)?

### Takeaway
No paper tests a wikilink graph with PPR directly. Adjacent evidence says cheap graph construction plus PPR gives modest recall gains over BM25 and is "competitive with" strong hybrids, not clearly better; link quality and seed quality drive the result. Hand-authored links should be a cleaner graph than NER co-occurrence, but that is untested.

### Cited Findings
- SPRIG (arXiv Feb 2026): CPU-only, no LLM. Graph is NER entity–document co-occurrence; PPR seeded by BM25/dense hits. GraphHybrid beats BM25 on HotpotQA and 2Wiki Recall@10, beats RRF (BM25+dense fusion) on 2Wiki but falls short on HotpotQA; RRF-seeded PPR improves on RRF. Memory under 4 GB. Query time exceeds dense-only retrieval (seconds across thousands of queries; per-query p50/p95 in appendix, not captured). Authors state no head-to-head with HippoRAG/TERAG — [SPRIG](https://arxiv.org/html/2602.23372)
- Same paper: graph-only retrieval is sensitive to missed entities (seed errors); hub pruning cuts query time 16–28% with negligible recall change — [SPRIG](https://arxiv.org/html/2602.23372)
- GRIEVER (EMNLP 2025 industry): LLM-free graph retriever for multi-hop QA, hundreds of ms per multi-step retrieval, passage recall better than conventional retrievers and "in many cases comparable" to LLM-based GraphRAG on MuSiQue/2Wiki/HotpotQA (graph extracted from text) — [paper](https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-industry.174.pdf)
- HippoRAG 2 ablations: linking quality (query-to-triple vs NER-to-node) and passage nodes matter, i.e. the PPR graph's seed quality drives gains — [HippoRAG 2](https://arxiv.org/html/2502.14802)
- TERAG: LLM only for concept extraction, then non-LLM graph with PPR retrieval — [TERAG](https://arxiv.org/pdf/2509.18667)

### Inferences
- A plausible zero-LLM design: BM25 (+ optional local embedding) seeds, then 1-hop or PPR over wikilinks/backlinks with hub damping. This matches the SPRIG recipe with a better graph, and PPR over a few thousand nodes is milliseconds. Expected benefit: multi-hop and "related notes" recall, not single-fact lookup. Needs a local test on the user's own query set.
- Risks: sparse or over-linked hub notes; stale links; link semantics (untyped) cannot answer relation-specific questions.

### Gaps
- No found evaluation of Obsidian/wikilink graphs for retrieval, nor Wikipedia-hyperlink expansion without an LLM. SPRIG latency figures per query not captured.

## 5. Local / offline (Ollama) feasibility and quality drop

### Takeaway
Local operation works but extraction quality, structured-output reliability and speed degrade below about 7–30B, and projects themselves recommend 30B-class models. Embedding-only approaches (and link-graph PPR) avoid this.

### Cited Findings
- LightRAG README: local minimum for extraction "Qwen3-30B-A3B-Instruct"; slow models (<50 tokens/s) can time out on dense chunks; Ollama needs `OLLAMA_NUM_PARALLEL` matched to embedding concurrency and the embedder kept loaded — [LightRAG README](https://github.com/HKUDS/LightRAG)
- Graphiti: structured-output failures "particularly problematic when using smaller models"; example uses `deepseek-r1:7b` via Ollama plus `nomic-embed-text` — [Graphiti README](https://github.com/getzep/graphiti)
- Small study (arXiv 2026, healthcare schema docs, MS GraphRAG, single consumer GPU): models below about 7B could not complete the pipeline; Qwen 2.5 7B scored best on manual 1–5 ratings (3.0 global, 3.3 local); Mistral 7B worst; graph size and answer quality decoupled; Ollama default lacks repetition penalty. Manual scores by authors, weak evidence — [arXiv 2605.20815](https://arxiv.org/abs/2605.20815)
- Separate Medium test on vLLM/RTX 3090: Llama 3.1 8B few-shot triple F1 0.732 with 20% schema conformance; Mistral 7B 100% conformance, F1 0.549; fuzzy-match choices moved F1 by 15–34% — [Medium](https://medium.com/graph-praxis/building-knowledge-graphs-with-local-llms-from-benchmarking-to-fine-tuning-ed572268aa3f)
- HippoRAG 2 paper reports results with open-source Llama-3.3-70B as extractor and reader (not a small-model test) — [HippoRAG 2](https://arxiv.org/html/2502.14802)

### Inferences
- "Offline, no API key, under 2 s" is plausible for query time only if indexing is done once on a capable model or avoided. LLM-extraction indexing on a laptop CPU with a 7B model would be slow (LightRAG's own 710 s on its benchmark corpus with a hosted LLM suggests hours for thousands of notes; my extrapolation).

### Gaps
- No quantified quality drop for small local models on standard multi-hop benchmarks for any named system.

## 6. Query latency

### Takeaway
Graph retrieval is slower and sends more context than vector RAG in independent tests. Sub-second claims are vendor-reported.

### Cited Findings
- GraphRAG ~2.3x latency over RAG on average (cited from Zhou et al.) — [GraphRAG-Bench](https://arxiv.org/html/2506.05690v3)
- In Han et al. (Llama 3.1-70B): retrieval time RAG 1,724 vs GraphRAG 1,249 vs Integration 2,973 (units as in paper, not stated in my extraction); generation time 3,640 vs 6,272 vs 9,674 — [paper](https://arxiv.org/html/2502.11371v2)
- Graphiti: "typically sub-second" query latency (vendor marketing in README) — [Graphiti README](https://github.com/getzep/graphiti)
- LazyGraphRAG query cost depends on the relevance-test budget (100, 500, 1500); each test is an LLM call, so query-time LLM use is substantial for higher budgets — [LazyGraphRAG blog](https://www.microsoft.com/en-us/research/blog/lazygraphrag/)
- SPRIG: PPR query time above dense-only retrieval; GRIEVER: hundreds of ms — [SPRIG](https://arxiv.org/html/2602.23372); [GRIEVER](https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-industry.174.pdf)

### Inferences
- Under 2 s retrieval is easy for link-graph/PPR or BM25+embedding; hard for LazyGraphRAG/DRIFT/HippoRAG 2 (online LLM triple filter) without a hosted fast model.

### Gaps
- No uniform per-query latency table across the named systems.

## 7. Temporal / agent-memory graphs for stale facts

### Takeaway
Graphiti is the only system here with first-class bi-temporal edges and fact invalidation. The idea is relevant to stale notes, but it solves it via LLM extraction on streams; for markdown notes, frontmatter dates and supersede links give a cheaper approximation.

### Cited Findings
- Zep/Graphiti paper: two timelines (event time and ingestion time); facts have validity windows and are invalidated rather than deleted; reported LongMemEval gains and 90% latency reduction (vendor) — [Zep paper](https://arxiv.org/html/2501.13956)
- README: "Query what's true now, or what was true at any point in time"; every fact traces to source episodes; incremental ingestion with no batch recompute — [Graphiti README](https://github.com/getzep/graphiti)
- Independent evidence that static GraphRAG struggles with time: 16.6% accuracy drop on time-sensitive queries — [GraphRAG-Bench citing Han et al.](https://arxiv.org/html/2506.05690v3)
- LightRAG claims incremental updates vs GraphRAG's rebuild (vendor) — [LightRAG arXiv](https://arxiv.org/abs/2410.05779v3)

### Inferences
- A notes-based approach: `valid_from`/`superseded_by` frontmatter plus `[[wikilink]]` supersession edges, with retrieval demoting superseded notes; this needs no LLM. Untested here.

### Gaps
- No independent (non-Zep) benchmark of Graphiti's temporal handling found.

## Overall fit (inference)
- Full LLM-extraction indexers (GraphRAG, LightRAG, Cognee, Graphiti) conflict with "no API key, offline, low friction" and give mixed gains on single-fact queries.
- Closest fit: BM25 + local embeddings, then wikilink 1-hop / PPR expansion with hub damping (SPRIG-style recipe on a human-authored graph). Evidence is adjacent, not direct; validate with a local query set before committing.
