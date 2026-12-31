import os

def smart_test():
    return "Smart shop is working"

def smart_schema():
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        names = [k for k in os.environ if "DATABASE" in k or "POSTGRES" in k]
        return f"<pre style='font-size:20px;white-space:pre-wrap'>No DATABASE_URL. Related settings: {names}</pre>"
    try:
        import psycopg2
        con = psycopg2.connect(url)
        cur = con.cursor()
        cur.execute("SELECT table_name, column_name, data_type FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name, ordinal_position")
        out, current = [], None
        for table, col, typ in cur.fetchall():
            if table != current:
                out.append(f"\n{table}:")
                current = table
            out.append(f"  {col} ({typ})")
        con.close()
        text = "\n".join(out) or "Connected, but no tables found"
    except Exception as e:
        text = f"ERROR: {e}"
    return f"<pre style='font-size:20px;white-space:pre-wrap'>{text}</pre>"
