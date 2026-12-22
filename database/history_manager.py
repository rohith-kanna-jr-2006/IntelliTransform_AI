import sqlite3

def _db():
    db = sqlite3.connect("history.db")
    db.execute("CREATE TABLE IF NOT EXISTS h(time TEXT DEFAULT CURRENT_TIMESTAMP, kind TEXT, detail TEXT)")
    return db

def log(kind, detail):
    db = _db()
    with db:
        db.execute("INSERT INTO h(kind, detail) VALUES(?, ?)", (kind, detail))
    db.close()

def recent(n=100):
    db = _db()
    rows = db.execute("SELECT * FROM h ORDER BY rowid DESC LIMIT ?", (n,)).fetchall()
    db.close()
    return [{"time (UTC)": t, "type": k, "detail": d} for t, k, d in rows]
