from config import settings as S
from core import store

def cite(c):
    return f"{c['source']}" + (f", p.{c['page']}" if c["page"] else "")

def context(hits):
    return "\n\n".join(f"[{i}] ({cite(c)}) {c['text']}" for i, c in enumerate(hits, 1))

def answer(question, model=None):
    hits = store.search(question)
    cov = store.coverage(question, " ".join(c["text"] for c in hits))
    sim = max((c["similarity"] for c in hits), default=0.0)
    ok = bool(hits) and cov >= S.MIN_COVERAGE
    text = "Insufficient evidence in the uploaded documents."
    if ok:
        text = store.generate("Answer only from the evidence and cite it like [1]. If it does not answer the "
                              f"question, reply INSUFFICIENT.\n\nEVIDENCE:\n{context(hits)}\n\nQUESTION: {question}\nANSWER:", model)
        ok = "INSUFFICIENT" not in text.upper()
    return {"answer": text, "hits": hits, "coverage": cov, "similarity": sim, "sufficient": ok}
