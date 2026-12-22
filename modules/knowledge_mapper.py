from collections import Counter
from itertools import combinations
from core.documents import words

def build(chunks, top=10):
    sets = [{w for w in words(c["text"]) if len(w) > 3} for c in chunks]
    topics = [w for w, _ in Counter(w for s in sets for w in s).most_common(top)]
    edges = Counter(p for s in sets for p in combinations(sorted(s & set(topics)), 2))
    dot = ["graph G {", "node [shape=box, style=rounded];"] + [f'"{t}";' for t in topics]
    dot += [f'"{a}" -- "{b}" [label="{n}"{", style=dashed" if n == 1 else ""}];' for (a, b), n in edges.most_common(20)]
    weak = [t for t in topics if sum(n for p, n in edges.items() if t in p) <= 1]
    return "\n".join(dot + ["}"]), weak
