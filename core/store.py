import math, requests
from functools import lru_cache
from collections import Counter
from config import settings as S
from core.documents import words, chunk, dedupe, extract, digest

def _post(path, body):
    try:
        r = requests.post(S.OLLAMA + path, json=body, timeout=(5, 180))
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        raise RuntimeError(f"Ollama error. Is it running and the model pulled? ({e})")

def models():
    try:
        response = requests.get(S.OLLAMA + "/api/tags", timeout=3)
        response.raise_for_status()
        return [m["name"] for m in response.json().get("models", [])]
    except Exception:
        return []

def generate(prompt, model=None):
    return _post("/api/generate", {"model": model or S.LLM, "prompt": prompt, "stream": False,
                 "options": {"temperature": 0.1, "num_ctx": 4096}})["response"].strip()

def embed(texts):
    out = []
    for i in range(0, len(texts), 16):
        out += _post("/api/embed", {"model": S.EMBED, "input": texts[i:i + 16]})["embeddings"]
    return out

@lru_cache(maxsize=1)
def collection():
    import chromadb
    return chromadb.PersistentClient(path="chroma_db").get_or_create_collection("docs", metadata={"hnsw:space": "cosine"})

def all_chunks():
    d = collection().get(include=["documents", "metadatas"])
    return [{"id": i, "text": t, **m} for i, t, m in zip(d["ids"], d["documents"], d["metadatas"])]

def ingest(name, data):
    """A new version of a file (same name) replaces the old one."""
    col, h = collection(), digest(data)
    old = col.get(where={"source": name}, include=["metadatas"])
    if old["ids"] and old["metadatas"][0]["hash"] == h:
        return "unchanged"
    chunks = dedupe(chunk(extract(name, data)))
    if not chunks:
        raise RuntimeError("No text found (scanned PDFs need OCR).")
    vectors = embed(["search_document: " + c["text"] for c in chunks])
    col.add(ids=[f"{name}:{h[:12]}:{i}" for i in range(len(chunks))], embeddings=vectors,
            documents=[c["text"] for c in chunks],
            metadatas=[{"source": name, "page": c["page"], "heading": c["heading"], "hash": h} for c in chunks])
    if old["ids"]:
        col.delete(ids=old["ids"])
    return f"{len(chunks)} chunks stored"

def bm25(query, texts, k=1.5, b=0.75):
    docs = [Counter(words(t)) for t in texts]
    avg = sum(sum(d.values()) for d in docs) / max(len(docs), 1) or 1
    scores = [0.0] * len(docs)
    for term in set(words(query)):
        n = sum(term in d for d in docs)
        idf = math.log(1 + (len(docs) - n + 0.5) / (n + 0.5))
        for i, d in enumerate(docs):
            f = d[term]
            scores[i] += idf * f * (k + 1) / (f + k * (1 - b + b * sum(d.values()) / avg))
    return scores

def coverage(query, text):
    q = set(words(query))
    return len(q & set(words(text))) / len(q) if q else 0.0

def search(query, k=4):
    chunks = all_chunks()
    if not chunks:
        return []
    res = collection().query(query_embeddings=embed(["search_query: " + query]), n_results=min(20, len(chunks)))
    sim = {i: 1 - d for i, d in zip(res["ids"][0], res["distances"][0])}
    kw = bm25(query, [c["text"] for c in chunks])
    by_vec = {i: r for r, i in enumerate(res["ids"][0])}
    by_kw = {chunks[j]["id"]: r for r, j in enumerate(sorted(range(len(chunks)), key=lambda j: -kw[j])) if kw[j] > 0}
    for c in chunks:
        rrf = sum(1 / (60 + r[c["id"]]) for r in (by_vec, by_kw) if c["id"] in r)
        c["similarity"] = sim.get(c["id"], 0.0)
        c["coverage"] = coverage(query, c["text"])
        c["score"] = rrf * (1 + c["coverage"])  # light rerank, no extra model
    return sorted(chunks, key=lambda c: -c["score"])[:k]
