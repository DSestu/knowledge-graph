"""Search: FTS5 (or pure-Python BM25) over notes, 1-hop wikilink expansion, opt-in tiers."""
import hashlib
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from pathlib import Path

from . import vault as V

# column weights: title, aliases, tags, description, body
WEIGHTS = (10.0, 8.0, 5.0, 3.0, 1.0)
WORD = re.compile(r"\w+", re.UNICODE)


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def terms(q):
    # crude plural strip (en/fr), mirrors porter on the FTS side closely enough for short queries
    return [w[:-1] if len(w) > 3 and w[-1] in "sx" else w for w in WORD.findall(fold(q))]


def fields(n):
    return (n["title"], " ".join(n["aliases"]), " ".join(n["tags"]), n["description"], n["body"])


def has_fts5():
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        return True
    except sqlite3.OperationalError:
        return False


def fts5_rank(notes, query):
    """Indices of notes, best first. Rebuilt in memory each call so it is never stale."""
    with closing(sqlite3.connect(":memory:")) as db:
        return _fts5(db, notes, query)


def _fts5(db, notes, query):
    db.execute("CREATE VIRTUAL TABLE n USING fts5(title, aliases, tags, description, body,"
               " tokenize='porter unicode61 remove_diacritics 2')")
    db.executemany("INSERT INTO n(rowid, title, aliases, tags, description, body) VALUES (?,?,?,?,?,?)",
                   [(i, *fields(n)) for i, n in enumerate(notes)])
    words = WORD.findall(query)
    if not words:
        return []
    match = " OR ".join('"%s"*' % w.replace('"', "") for w in words)  # quoted: no FTS syntax errors
    sql = f"SELECT rowid FROM n WHERE n MATCH ? ORDER BY bm25(n, {', '.join(map(str, WEIGHTS))})"
    return [r[0] for r in db.execute(sql, (match,))]


def bm25_rank(notes, query, k1=1.2, b=0.75):
    """Pure-Python fallback for Pythons built without FTS5. Same column weights, prefix match."""
    docs = []
    for n in notes:
        tf = Counter()
        for w, text in zip(WEIGHTS, fields(n)):
            for t in terms(text):
                tf[t] += w
        docs.append(tf)
    avg = sum(sum(d.values()) for d in docs) / max(len(docs), 1)
    q = terms(query)
    scores = []
    for i, d in enumerate(docs):
        dl, s = sum(d.values()), 0.0
        for t in q:
            f = sum(c for term, c in d.items() if term.startswith(t))
            if not f:
                continue
            df = sum(1 for x in docs if any(term.startswith(t) for term in x))
            idf = math.log(1 + (len(docs) - df + 0.5) / (df + 0.5))
            s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / avg))
        if s:
            scores.append((s, i))
    return [i for _, i in sorted(scores, key=lambda x: -x[0])]


def rrf(rankings, k=60):
    """Reciprocal rank fusion of several rankings (lists of ids, best first)."""
    score = Counter()
    for r in rankings:
        for pos, i in enumerate(r):
            score[i] += 1.0 / (k + pos + 1)
    return [i for i, _ in score.most_common()]


def pagerank(adj, seeds, alpha=0.85, iters=30):
    """Personalized PageRank over the wikilink graph, restarting at `seeds` (HippoRAG-style)."""
    if not seeds:
        return {}
    restart = {s: 1.0 / len(seeds) for s in seeds}
    p = dict(restart)
    for _ in range(iters):
        nxt = {s: (1 - alpha) * w for s, w in restart.items()}
        for node, w in p.items():
            out = adj.get(node) or ()
            for m in out:
                nxt[m] = nxt.get(m, 0.0) + alpha * w / len(out)
        p = nxt
    return p


def neighbours(hit_stems, adj, cap=8):
    """1-hop links/backlinks of the hits, not hits themselves, hubs damped."""
    score = Counter()
    for h in hit_stems:
        for m in adj.get(h, ()):
            if m not in hit_stems:
                score[m] += 1.0 / math.log(2 + len(adj[m]))
    return [m for m, _ in score.most_common(cap)]


def embed_rank(vault, notes, query, model):
    """Cosine ranking with fastembed; vectors cached per note content hash in .cache/."""
    from fastembed import TextEmbedding  # opt-in tier: imported only when enabled
    cache_path = Path(vault) / ".cache" / "embeddings.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    if cache.get("model") != model:
        cache = {"model": model, "vectors": {}}
    emb = TextEmbedding(model_name=model, cache_dir=str(Path.home() / ".cache" / "kg" / "models"))
    texts = {hashlib.sha1("\n".join(fields(n)).encode()).hexdigest(): "\n".join(fields(n))[:4000] for n in notes}
    missing = [h for h in texts if h not in cache["vectors"]]
    if missing:
        for h, v in zip(missing, emb.embed([texts[h] for h in missing])):
            cache["vectors"][h] = [round(float(x), 5) for x in v]
    cache["vectors"] = {h: cache["vectors"][h] for h in texts}  # drop vectors of deleted notes
    cache_path.parent.mkdir(exist_ok=True)
    cache_path.write_text(json.dumps(cache))
    qv = [float(x) for x in next(iter(emb.query_embed([query])))]
    keys = list(texts)
    return cosine_rank([cache["vectors"][h] for h in keys], qv)


def cosine_rank(vectors, qv):
    def cos(a, b):
        num = sum(x * y for x, y in zip(a, b))
        den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)) or 1.0
        return num / den
    return sorted(range(len(vectors)), key=lambda i: -cos(vectors[i], qv))


def search(vault, query, k=8, cfg=None):
    """Ranked notes and their neighbours: {"hits": [note], "neighbours": [note], "engine": str}."""
    notes = V.load(vault)
    if not notes:
        return {"hits": [], "neighbours": [], "engine": "empty"}
    cfg = cfg if cfg is not None else V.config(vault)
    engine = "fts5" if has_fts5() else "bm25"
    lexical = fts5_rank(notes, query) if engine == "fts5" else bm25_rank(notes, query)
    rankings = [lexical]
    if cfg.get("embeddings"):
        rankings.append(embed_rank(vault, notes, query, cfg.get("embedding_model")))
        engine += "+embeddings"
    by_stem, adj = V.graph(notes)
    index_of = {n["stem"].lower(): i for i, n in enumerate(notes)}
    if cfg.get("graph"):
        seeds = [notes[i]["stem"].lower() for i in rrf(rankings)[:k]]
        pr = pagerank(adj, seeds)
        rankings.append([index_of[s] for s, _ in sorted(pr.items(), key=lambda x: -x[1])])
        engine += "+graph"
    order = (rrf(rankings) if len(rankings) > 1 else lexical)[:k]
    hits = [notes[i] for i in order]
    near = neighbours({n["stem"].lower() for n in hits}, adj)
    return {"hits": hits, "neighbours": [by_stem[s] for s in near], "engine": engine}
