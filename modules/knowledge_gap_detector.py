from core import store
from core.rag import context, cite

def analyse(chunks, model=None):
    step = max(len(chunks) // 8, 1)
    return store.generate("Using only this text, give: 1) a short summary 2) covered topics "
                          "3) topics mentioned but not explained.\n\n" + context(chunks[::step][:8]), model)

def compare(reference):
    """One topic per line. Status comes from retrieval term coverage, not the LLM."""
    rows = []
    for topic in [t.strip("-• ").strip() for t in reference.splitlines() if t.strip()]:
        hits = store.search(topic, 3)
        cov = max((store.coverage(topic, c["text"]) for c in hits), default=0)
        mentions = sum(store.coverage(topic, c["text"]) >= 0.6 for c in store.all_chunks())
        status = "Missing" if cov < 0.34 else "Covered" if cov >= 0.6 and mentions > 1 else "Incomplete"
        rows.append({"Topic": topic, "Status": status,
                     "Evidence": cite(hits[0]) if status != "Missing" else "none found",
                     "Suggestion": {"Missing": "Add a section or reference on this",
                                    "Incomplete": "Expand with explanation and an example",
                                    "Covered": "-"}[status]})
    return rows

def contradictions(topic, model=None):
    return store.generate("Do any of these passages contradict each other? Quote both with their numbers, "
                          "or reply 'None found'.\n\n" + context(store.search(topic, 4)), model)
