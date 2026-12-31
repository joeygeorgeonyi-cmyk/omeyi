import os

def smart_test():
    return "Smart shop is working"

def smart_schema():
    import psycopg2
    con = psycopg2.connect(os.environ["DATABASE_URL"])
    cur = con.cursor()
    cur.execute("SELECT table_name, column_name, data_type FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('users','staff','shops','branches') ORDER BY table_name, ordinal_position")
    out, current = [], None
    for table, col, typ in cur.fetchall():
        if table != current:
            out.append(f"\n{table}:")
            current = table
        out.append(f"  {col} ({typ})")
    con.close()
    return "<pre style='font-size:20px;white-space:pre-wrap'>" + "\n".join(out) + "</pre>"
