import io, re, hashlib

def extract(name, data):
    """Return [(page, text)]. Page is 0 for plain text."""
    if name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        return [(i + 1, p.extract_text() or "") for i, p in enumerate(PdfReader(io.BytesIO(data)).pages)]
    return [(0, data.decode("utf-8", errors="ignore"))]

HEADING = re.compile(r"^(#{1,4} .+|\d+(\.\d+)*[.)]? [A-Z].{0,60}|[A-Z][A-Z &-]{3,60})$")

def chunk(pages, size=900):
    """Split on headings and size; carry the last line over as overlap."""
    out, heading = [], ""
    for page, text in pages:
        buf = []
        def flush():
            body = " ".join(buf).strip()
            if body:
                out.append({"text": f"{heading}: {body}" if heading else body, "page": page, "heading": heading})
        for line in text.splitlines():
            line = re.sub(r"\s+", " ", line).strip()
            if not line:
                continue
            if HEADING.match(line):
                flush(); buf = []; heading = line.lstrip("# ")
                continue
            for part in (line[i:i + size] for i in range(0, len(line), size)):
                if buf and len(" ".join(buf)) + len(part) > size:
                    flush(); buf = buf[-1:] if len(buf[-1]) < 200 else []
                buf.append(part)
        flush()
    return out

def words(t):
    stop = set("the a an and or of to in is are was for on with this that it as by be from at which can has have".split())
    return [w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in stop and len(w) > 1]

def dedupe(chunks):
    kept, sets = [], []
    for c in chunks:
        s = set(words(c["text"]))
        if s and not any(len(s & o) / len(s | o) > 0.9 for o in sets):
            kept.append(c); sets.append(s)
    return kept

def digest(data):
    return hashlib.sha256(data).hexdigest()
