from core.documents import chunk, dedupe
from core.store import bm25
from modules.what_if_simulator import simulate, find_values
from modules.knowledge_mapper import build

text = open("sample/supermarket.txt", encoding="utf-8").read()
chunks = dedupe(chunk([(0, text)]))
assert len(chunks) == 3
assert len(dedupe(chunks + chunks)) == 3
scores = bm25("home delivery", [c["text"] for c in chunks])
assert scores.index(max(scores)) == 2
assert find_values(text) == {"price": 2000, "cost": 1500, "discount": 10}
r = {x["discount_%"]: x for x in simulate(2000, 1500, 10)}
assert (r[10]["selling_price"], r[10]["profit"], r[10]["margin_%"]) == (1800, 300, 16.67)
assert (r[15]["profit"], r[20]["profit"], r[5]["profit"]) == (200, 100, 400)
assert build(chunks)[0].startswith("graph")
print("All tests passed")
