# Local embedding and hybrid (BM25 + vector) retrieval for a zero-friction Claude Code plugin

Research date: 2026-12-09. Package versions/sizes below were read from the PyPI JSON API and Hugging Face model API on that date (PyPI: https://pypi.org/pypi/<pkg>/json ; HF: https://huggingface.co/api/models/<id>?blobs=true), cited per line as "PyPI"/"HF API".

## Candidate local embedding stacks: footprint, size, licence, latency

### Takeaway
Two realistic tiers. (1) Torch-free static embeddings (model2vec, potion-base-8M: 30 MB model, MIT, pure-wheel install, ms-level CPU encode) fit "zero friction" best. (2) ONNX-based (fastembed + bge-small / multilingual-e5-small, 130-470 MB model downloads, ~17-28 MB onnxruntime wheel) is the quality step-up with no torch. Anything pulling torch (sentence-transformers, txtai) costs 125-540 MB of wheels and is a poor fit.

### Cited Findings
- model2vec 0.12.1 (released 2026-12-05) is MIT; its own wheel is 0.1 MB; deps: numpy, safetensors, tokenizers, tqdm, huggingface-hub, jinja2, and model2vec-rs (Rust wheel, 3.0-3.8 MB per platform, incl. win_amd64, macOS arm64/x86_64, linux x86_64/aarch64; musllinux 10.6 MB). No torch. — PyPI [model2vec](https://pypi.org/pypi/model2vec/json), [model2vec-rs](https://pypi.org/pypi/model2vec-rs/json)
- `pip install model2vec` is the base install; quickstart is `StaticModel.from_pretrained(...)` then `.encode()`. — [model2vec README](https://github.com/MinishLab/model2vec)
- potion-base-8M: safetensors 30.2 MB, MIT. potion-base-32M / potion-retrieval-32M: 129.2 MB, MIT. potion-multilingual-128M: 512.4 MB (safetensors), MIT, last modified 2026-04-07. — HF API: [potion-base-8M](https://huggingface.co/api/models/minishlab/potion-base-8M?blobs=true), [32M](https://huggingface.co/api/models/minishlab/potion-base-32M?blobs=true), [multilingual-128M](https://huggingface.co/api/models/minishlab/potion-multilingual-128M?blobs=true)
- potion-multilingual-128M is distilled from BAAI/bge-m3, trained with Tokenlearn on 2M C4 sentences across 101 languages; "most performant static multilingual model", mean task score 47.31 (90.86% of LaBSE). — [model card](https://huggingface.co/minishlab/potion-multilingual-128M)
- fastembed 0.9.1 (2026-10-24) Apache-2.0, 0.2 MB wheel; depends on onnxruntime (version pins exclude 1.24.0/1.24.1; py3.10 capped <1.24), numpy, tokenizers, requests, tqdm; no torch. Default model BAAI/bge-small-en-v1.5 (384-d), downloaded on first use to a temp-dir cache by default (set `cache_dir`/`FASTEMBED_CACHE_PATH`); `local_files_only=True` supports offline use. — [PyPI fastembed](https://pypi.org/pypi/fastembed/json), [fastembed README](https://github.com/qdrant/fastembed)
- onnxruntime 1.32.0 (2026-11-13) MIT; wheels 16.7 MB (win_amd64) to 27.8 MB (linux x86_64), 22.5 MB macOS arm64. — [PyPI onnxruntime](https://pypi.org/pypi/onnxruntime/json)
- Basic Memory notes ONNX Runtime dropped Intel Mac (x86_64) wheels from v1.24 and suggests `onnxruntime<1.24` there. — [Basic Memory docs search](https://www.mintlify.com/basicmachines-co/basic-memory/advanced/semantic-search) (as summarised by search; not re-verified on PyPI; PyPI for 1.32.0 lists no macOS x86_64 wheel in the files I filtered, which is consistent)
- sentence-transformers 6.3.0 (Apache-2.0) requires torch>=2.2, transformers 5.x, scikit-learn, scipy. torch 2.15.0 wheels: 126.7 MB (win), 138.6 MB (macOS arm64), ~539 MB (linux x86_64, with CUDA deps in requires_dist). txtai 9.15.0 also requires torch and faiss-cpu. — [PyPI sentence-transformers](https://pypi.org/pypi/sentence-transformers/json), [torch](https://pypi.org/pypi/torch/json), [txtai](https://pypi.org/pypi/txtai/json)
- Model files (HF API): all-MiniLM-L6-v2 ONNX 90.4 MB (int8 variants ~23 MB), Apache-2.0; bge-small-en-v1.5 ONNX 133 MB, MIT; multilingual-e5-small ONNX 470 MB (O4 235 MB, int8 118 MB), MIT; nomic-embed-text-v1.5 547 MB (int8 137 MB), Apache-2.0; embeddinggemma-300m safetensors 1.21 GB, Gemma licence (not OSI). — [all-MiniLM](https://huggingface.co/api/models/sentence-transformers/all-MiniLM-L6-v2?blobs=true), [bge-small](https://huggingface.co/api/models/BAAI/bge-small-en-v1.5?blobs=true), [me5-small](https://huggingface.co/api/models/intfloat/multilingual-e5-small?blobs=true), [nomic](https://huggingface.co/api/models/nomic-ai/nomic-embed-text-v1.5?blobs=true), [embeddinggemma](https://huggingface.co/api/models/google/embeddinggemma-300m?blobs=true)
- EmbeddingGemma: 300M params, trained on 100+ languages; QAT quant MTEB(Eng,v2) mean 69.31 (Q4_0) / 69.49 (Q8_0). QMD uses the Q8_0 GGUF (~300 MB). — [model card](https://huggingface.co/google/embeddinggemma-300m), [QMD README](https://github.com/tobi/qmd)
- sqlite-vec 0.1.9 (2026-03-31): MIT/Apache-2.0 dual, no Python deps, wheels 0.1-0.3 MB for linux x86_64/aarch64, macOS x86_64/arm64, win_amd64; pure C, "pre-v1, expect breaking changes"; `vec0` virtual tables, brute-force search. — [PyPI sqlite-vec](https://pypi.org/pypi/sqlite-vec/json), [sqlite-vec README](https://github.com/asg017/sqlite-vec)
- LanceDB 0.42.1 wheels 81-100 MB; chromadb 1.5.9 wheels 22-24 MB. — PyPI [lancedb](https://pypi.org/pypi/lancedb/json), [chromadb](https://pypi.org/pypi/chromadb/json)
- bm25s 0.3.17 (pure-python wheel 0.1 MB, numpy/scipy-based); rank-bm25 0.2.2 (Apache-2.0, numpy only, unmaintained since 2022). — PyPI [bm25s](https://pypi.org/pypi/bm25s/json), [rank-bm25](https://pypi.org/pypi/rank-bm25/json)
- Static-model speed: Model2Vec claims "orders of magnitude faster" than transformer encoders; its classification-training table shows ~81,000 samples/s (model2vec finetuned classifier) vs 274 (MiniLM fine-tuned) -- a different task, but the encode-path ratio is the same order of magnitude. — [results README](https://github.com/MinishLab/model2vec/blob/main/results/README.md), [potion-base-8M card](https://huggingface.co/minishlab/potion-base-8M)
- Basic Memory ships fastembed + sqlite-vec as core deps and defaults to BAAI/bge-small-en-v1.5 (384-d); model is downloaded on first startup. — [Basic Memory semantic search docs](https://docs.basicmemory.com/concepts/semantic-search)
- QMD needs Node >=22 and Bun >=1.0, Homebrew SQLite on macOS (for extension loading); downloads three GGUF models (~300 MB embed, ~640 MB reranker, ~1.1 GB query expansion) to `~/.cache/qmd/models/`. — [QMD README](https://github.com/tobi/qmd)

### Inferences
- Static (model2vec) total install is ~4 MB of wheels plus a 30 MB model (English) or 512 MB (multilingual 128M, fp32); fastembed route is ~25 MB wheels plus 133 MB (bge-small, English only) or 118-470 MB (multilingual-e5-small).
- For 10-5000 notes (maybe ~5-50k chunks), brute-force vector scan (numpy or sqlite-vec) is easily <100 ms; sqlite-vec is not needed for speed, only for convenience. A plain numpy .npy matrix would avoid the pre-v1 extension and extension-loading problems (e.g. macOS system SQLite cannot load extensions, which is why QMD asks for Homebrew SQLite). This is my reasoning, not a sourced benchmark.
- I did not measure CPU latency myself; no sourced per-query ms figure for fastembed/bge-small was found.

### Gaps
- No sourced CPU latency (ms/query, docs/s) for fastembed + bge-small or multilingual-e5-small; no sourced indexing throughput for 5000 notes.
- Not checked: ollama embeddings footprint (requires a running server, so excluded by "no server"), txtai/Chroma details beyond PyPI metadata.
- Quantized fp16/int8 variants of potion-multilingual-128M were not verified (HF lists "5 quantizations" on the model tree only).

## Retrieval quality vs BM25, model2vec vs MiniLM, multilingual

### Takeaway
Static embeddings alone do NOT beat BM25 on English retrieval (potion-base-8M retrieval ~31 vs MiniLM ~43; BM25 ~41 on BEIR-15 per Model2Vec's own benchmark), so a static model is mainly useful as a complement in hybrid, not a BM25 replacement. Small transformer encoders (bge-small, multilingual-e5-small) beat MiniLM on retrieval.

### Cited Findings
- potion-base-8M: average 51.32 (91.96% of all-MiniLM-L6-v2). — [potion-base-8M card](https://huggingface.co/minishlab/potion-base-8M)
- Per-task table: potion-base-8M Avg(All) 51.32, Retrieval 31.11; all-MiniLM-L6-v2 Avg 55.80, Retrieval 42.92. Note the source is a third-party mirror README (tokiers) copying the Model2Vec table; column labels differ across sources. — [tokiers/potion-base-2M README](https://huggingface.co/tokiers/potion-base-2M/blob/main/README.md); search-summary also at [MiniLM vs potion](https://alphasignal.ai/model/minish-lab-s-potion-base-8m-runs-500x-faster-than-transformers-at-30mb)
- Model2Vec's newer blink-8M: mean task 55.35 (93.77% of MiniLM). On BEIR-15: blink-8M 37.7, BM25 (bm25s, Lucene k1=0.9 b=0.4, stemmed) 41.3, "shimmer" (sparse static model) 43.0; RTEB(eng): 30.8 / 32.2 / 39.6. So a static dense model is below BM25 on BEIR. — [Model2Vec results README](https://github.com/MinishLab/model2vec/blob/main/results/README.md)
- MMTEB (multilingual): potion-multilingual-128M mean task 47.67, retrieval 41.22; blink-multilingual-64M 51.60 / retrieval 47.52; LaBSE 52.06 / retrieval 33.17. — [Model2Vec results README](https://github.com/MinishLab/model2vec/blob/main/results/README.md)
- MTEB retrieval averages (original MTEB): all-MiniLM-L6-v2 41.95, multilingual-e5-small 46.64. — [MTEB model_meta mirror](https://huggingface.co/spaces/Nymbo/MTEB-Arena/raw/main/model_meta.py)
- MTEB English v2 retrieval (third-party blog): bge-small-en-v1.5 53.86, all-MiniLM-L6-v2 42.92. — [supermemory.ai](https://supermemory.ai/blog/best-open-source-embedding-models-benchmarked-and-ranked/) (secondary source; benchmark versions differ from the line above)
- BEIR paper: BM25 is a robust zero-shot baseline; dense models can underperform lexical ones out of domain. — [BEIR paper](https://arxiv.org/pdf/2104.08663v4)
- QMD says embeddinggemma-300M is English-optimised with limited CJK coverage and recommends Qwen3-Embedding-0.6B for multilingual; changing model requires full re-embed. — [QMD README](https://github.com/tobi/qmd)

### Inferences
- For EN+FR notes, English-only models (potion-base-8M, bge-small-en) are risky; candidates are potion-multilingual-128M (512 MB), multilingual-e5-small (118-470 MB ONNX), or BM25 with French stemming/accent folding as baseline. French is a supported language of all the multilingual candidates but no source gave a French-specific retrieval score.
- Mixing MTEB versions (v1 vs v2, Eng vs MMTEB) makes cross-model numbers non-comparable; the report writer should present them as indicative.

### Gaps
- No French-only retrieval benchmark (e.g. MTEB-French) numbers found for these small models.
- No benchmark on small markdown/personal-note corpora; all numbers are on academic BEIR/MTEB sets.
- multilingual-e5-small requires "query: "/"passage: " prefixes (known from model card convention) -- not verified in this session.

## Hybrid retrieval (RRF) evidence and rerankers

### Takeaway
Hybrid fusion consistently beats either side alone in vendor and Anthropic experiments; RRF is unsupervised and needs no score calibration. Adding a reranker gives a further large gain, but the small local cross-encoders cost 150 MB-1 GB and latency; for <5000 notes a reranker is optional.

### Cited Findings
- Anthropic Contextual Retrieval (Sept 2024): top-20 retrieval failure rate 5.7% baseline embeddings; contextual embeddings 3.7% (-35%); contextual embeddings + contextual BM25 2.9% (-49%); plus Cohere reranking 1.9% (-67%). Takeaways listed: "Embeddings+BM25 is better than embeddings on their own"; "Reranking is better than no reranking". Note: needs an LLM call per chunk to add context, and the reranker is the Cohere API -- not local. — [Anthropic](https://www.anthropic.com/research/contextual-retrieval)
- Elastic BEIR (9 datasets): RRF raised average NDCG@10 by 1.4% over ELSER (learned sparse) alone and 18% over BM25 alone; fused result matched or beat BM25 on every dataset; RRF is unsupervised, k=60 suggested by the original paper (Elastic used k=20, N=1000); hybrid works best when both retrievers have similar accuracy; a tuned weighted combination beat RRF with ~40 annotated queries. The "semantic" arm was a learned sparse model, not a dense bi-encoder. — [Elastic](https://www.elastic.co/search-labs/blog/improving-information-retrieval-elastic-stack-hybrid)
- Weaviate offers rankedFusion (RRF-like) and relativeScoreFusion (default since v1.24) with an alpha weight; sources disagree on default alpha (0.5 in docs vs 0.75 in academy/forum); no benchmark found comparing them. — [Weaviate hybrid docs](https://docs.weaviate.io/weaviate/concepts/search/hybrid-search), [fusion blog](https://weaviate.io/blog/hybrid-search-fusion-algorithms)
- QMD pipeline: query expansion -> BM25 (FTS5) + vector per variant -> RRF k=60, original query x2 weight, top-rank bonus +0.05 (#1) / +0.02 (#2-3) -> top 30 -> LLM reranker (qwen3-reranker-0.6b) -> position-aware blend (ranks 1-3: 75% RRF/25% rerank; 4-10: 60/40; 11+: 40/60). Reranker and expansion can be disabled (`--no-rerank`). — [QMD README](https://github.com/tobi/qmd)
- Basic Memory hybrid: FTS + vector fused by RRF with a bonus for docs in both lists; optional cross-encoder reranking disabled by default (`reranker_provider: fastembed`, model `jinaai/jina-reranker-v1-tiny-en`, 20 candidates, 2000 chars per doc); `semantic_min_similarity` 0.55. — [Basic Memory docs](https://docs.basicmemory.com/concepts/semantic-search)
- fastembed rerankers (`TextCrossEncoder`): jina-reranker-v1-turbo-en 0.15 GB Apache-2.0; bge-reranker-base 1.04 GB MIT; jina-reranker-v2-base-multilingual 1.11 GB CC-BY-NC-4.0 (non-commercial). — [Qdrant FastEmbed rerankers](https://qdrant.tech/documentation/fastembed/fastembed-rerankers/)

### Inferences
- Reasonable default: BM25 (SQLite FTS5 or bm25s) + one dense retriever + RRF(k=60), reranker off by default and opt-in. jina-reranker-v1-tiny-en is English-only (name), so not suitable for French notes; the multilingual fastembed reranker is non-commercial licence.
- The 18% / 49% / 67% figures are on large academic or enterprise corpora; gains on small personal-note sets are unmeasured.

### Gaps
- No sourced reranker latency numbers on CPU; no study of hybrid gain with static (model2vec) embeddings specifically; no small-corpus hybrid evaluation.
- Vespa evidence was not retrieved.

## Index storage, incremental update, staleness

### Takeaway
Keep the vector index as a derived, gitignored cache with content-hash-based incremental re-embedding; commit only the markdown. Plugin-side persistent storage exists via `${CLAUDE_PLUGIN_DATA}`, but a repo-local cache keeps indexes per-repo.

### Cited Findings
- Basic Memory hashes each chunk; unchanged chunks skip re-embedding, only modified content re-embeds; `bm reindex` incremental vs `--full`; separate `--embeddings` and `--search` rebuilds; embeddings generated automatically on first startup for existing notes; changing model requires fixed vector dimension rebuild. — [Basic Memory docs](https://docs.basicmemory.com/concepts/semantic-search)
- QMD: index in SQLite (FTS5 + sqlite-vec) with `qmd update` / `qmd embed`; docs say to keep generated `*.lock.sqlite` and `*.pending-rename.json` sidecars out of version control; vectors are not cross-compatible between models (`qmd embed -f` to rebuild). — [QMD README](https://github.com/tobi/qmd)
- Claude Code: `${CLAUDE_PLUGIN_ROOT}` changes on plugin update so state must not be written there; `${CLAUDE_PLUGIN_DATA}` is a persistent directory, deleted on uninstall from the last location unless `--keep-data`; both are exported to hook and MCP stdio server processes together with `CLAUDE_PROJECT_DIR`. — [Plugins manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)
- fastembed default model cache is in the system temp dir and may be cleaned; set `FASTEMBED_CACHE_PATH`/`cache_dir`. — [fastembed README](https://github.com/qdrant/fastembed)

### Inferences
- Staleness strategy (my design suggestion, not sourced): store per-file mtime+sha256 and model id/dimension in the index; at query time stat the files in knowledge/ (thousands of stats is ms) and re-embed changed ones lazily, so agent-written notes are searchable immediately without a watcher; rebuild everything if model id changes. Committing vectors is not recommended: binary diffs, merge conflicts, model-version coupling.
- Point the model cache at `${CLAUDE_PLUGIN_DATA}` (or `~/.cache`) so the download happens once across repos.

### Gaps
- No source found on committing vs gitignoring vectors by other tools; Smart Connections storage format (the `.smart-env` folder) was not confirmed in this session.

## How existing tools do it

### Takeaway
Basic Memory (Python, fastembed + sqlite-vec, RRF hybrid, zero config) and QMD (Node, node-llama-cpp GGUF, BM25+vector+LLM rerank) are the closest references; QMD is higher quality but heavy (~2 GB of models, Node+Bun), Basic Memory is the lighter model to copy.

### Cited Findings
- Smart Connections (Obsidian): "zero-setup: ships with a local embedding model that just works"; embeddings created locally by default. The specific default model name was not confirmed here. — [Smart Connections README](https://github.com/brianpetro/obsidian-smart-connections)
- QMD (npm `@tobilu/qmd`, 2.9.0 seen on unpkg): CLI + MCP server (usable from Claude Code), SDK, commands `search` (BM25), `vsearch`, `query` (hybrid + rerank); optional remote OpenAI-compatible embeddings endpoint. — [QMD README](https://github.com/tobi/qmd), [unpkg 2.9.0](https://app.unpkg.com/@tobilu/qmd@2.9.0/files/README.md)
- Basic Memory v0.24: semantic search always on; any OpenAI-compatible endpoint (llama.cpp, Ollama, LM Studio, TEI, vLLM) can replace fastembed. — [Basic Memory docs](https://docs.basicmemory.com/concepts/semantic-search)

### Inferences
- Wikilink/graph signals (backlinks) are not in any of these retrieval pipelines per the sources read; a plugin could add link-based boosting cheaply (unsourced idea).

### Gaps
- Other Claude Code plugins with semantic search not surveyed (search budget exhausted).
- Smart Connections default model and storage not confirmed.

## What a plugin can rely on: packaging, uvx/npx

### Takeaway
Claude Code plugins can ship an MCP server (`.mcp.json` or inline `mcpServers`, stdio `command`/`args`), hooks, skills, and a `bin/` dir on PATH, with `${CLAUDE_PLUGIN_ROOT}`/`${CLAUDE_PLUGIN_DATA}` substitution. Whether `uvx`/`npx` exist on the user's machine is not guaranteed by anything I found.

### Cited Findings
- Plugin layout: skills, agents, hooks (`hooks/hooks.json`), MCP servers (`.mcp.json`), LSP, monitors, `bin/` (files on the Bash tool's PATH while the plugin is enabled; not installed by claude.ai/Cowork). MCP servers may be a .json path, an `.mcpb` bundle, or inline map such as `{"command":"node","args":["${CLAUDE_PLUGIN_ROOT}/server.js"]}`. — [Plugins manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)
- Variable substitution: `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, `${user_config.*}` resolve in hook commands, MCP stdio `command/args/env`; exec-form hooks keep Windows backslash paths. `claude plugin validate` checks `.mcp.json`. — [Plugins manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)
- uv install one-liners (Unix curl / Windows PowerShell) shown in a third-party project's README illustrate that uv must be installed separately. — [LightRAG README](https://github.com/HKUDS/LightRAG)

### Inferences
- A plugin-embedded Python MCP server launched with `uvx`/`uv run` would auto-create a venv and cache wheels (uv behaviour from general knowledge, not sourced here) but requires users to have uv; a Node/npx server relies on Node (QMD needs Node >=22, so version matters). A `SessionStart` hook that checks for `uv` and prints install guidance is an option.
- Pure-Python fallback (BM25 only, stdlib `sqlite3` FTS5) works with zero installs beyond Python; embeddings can be an opt-in upgrade. Graceful degradation (BM25 when model not yet downloaded) matches Basic Memory's observed behaviour of 503 on reranker first-download failure (they deliberately do not degrade for rerankers).

### Gaps
- No official statement of which runtimes (Node, Python, uv) Claude Code guarantees on user machines; not verified whether the native installer bundles Node.
- Did not confirm the hooks event list or timeouts for a SessionStart indexing hook.
- First-run download sizes assume Hugging Face Hub reachable; offline-first behaviour requires bundling the model in the plugin (30 MB potion-base-8M is the only candidate small enough to bundle in a git-hosted plugin; 512 MB multilingual is not).
