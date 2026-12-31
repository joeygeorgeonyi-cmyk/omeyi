import os, glob, sqlite3

def smart_test():
    return "Smart shop is working"

def smart_schema():
    out = []
    for path in glob.glob("*.db") + glob.glob("*.sqlite") + glob.glob("*.sqlite3") + glob.glob("**/*.db", recursive=True):
        out.append(f"DB FILE: {path}")
        try:
            con = sqlite3.connect(path)
            tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            for t in tables:
                cols = [f"{c[1]}:{c[2]}" for c in con.execute(f"PRAGMA table_info({t})")]
                out.append(f"{t} = {', '.join(cols)}")
            con.close()
        except Exception as e:
            out.append(f"ERROR: {e}")
    return "<pre>" + ("\n".join(out) if out else "No database file found in: " + os.getcwd() + " Files: " + ", ".join(os.listdir("."))) + "</pre>"
