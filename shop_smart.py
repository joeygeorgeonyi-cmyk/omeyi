import os, html
from flask import session, request, redirect
import psycopg2
from psycopg2.extras import RealDictCursor

FIELDS = [
    ("phone", "Phone number", "tel"),
    ("email", "Email", "email"),
    ("address", "Home address", "text"),
    ("date_of_birth", "Date of birth", "date"),
    ("gender", "Gender", "text"),
    ("next_of_kin_name", "Next of kin name", "text"),
    ("next_of_kin_phone", "Next of kin phone", "tel"),
]

def smart_test():
    return "Smart shop is working"

def smart_schema():
    return "Schema done"

def db():
    return psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=RealDictCursor)

def smart_profile():
    if "role" not in session:
        return redirect("/")
    con = db(); cur = con.cursor()
    for col, label, typ in FIELDS:
        cur.execute(f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {col} TEXT")
    con.commit()
    who = (session.get("username"), session.get("shop_id"))
    cur.execute("SELECT * FROM users WHERE username=%s AND shop_id=%s", who)
    user = cur.fetchone()
    if not user:
        con.close()
        return "<p style='font-size:20px;font-family:sans-serif'>No staff record for this login. Owner profile comes in a later step.</p>"
    msg = ""
    if request.method == "POST":
        vals = [request.form.get(col, "").strip() for col, label, typ in FIELDS]
        sets = ", ".join(f"{col}=%s" for col, label, typ in FIELDS)
        cur.execute(f"UPDATE users SET {sets} WHERE username=%s AND shop_id=%s", vals + list(who))
        con.commit()
        msg = "<p style='color:green'>Saved.</p>"
        cur.execute("SELECT * FROM users WHERE username=%s AND shop_id=%s", who)
        user = cur.fetchone()
    con.close()
    inputs = "".join(f"<label>{label}<br><input type='{typ}' name='{col}' value='{html.escape(user.get(col) or '', quote=True)}' style='width:100%;padding:12px;font-size:18px;margin:6px 0 16px'></label>" for col, label, typ in FIELDS)
    page = "<meta name=viewport content='width=device-width,initial-scale=1'>"
    page += "<div style='font-family:sans-serif;max-width:520px;margin:auto;padding:20px'>"
    page += "<h2>My Profile</h2>"
    page += f"<p><b>{html.escape(user.get('name') or '')}</b> ({html.escape(user.get('username') or '')})<br>Role: {html.escape(user.get('role') or '')}</p>"
    page += msg
    page += f"<form method=post>{inputs}"
    page += "<button style='width:100%;padding:14px;font-size:18px'>Save my details</button></form>"
    page += "<p><a href='/shop'>Back to dashboard</a></p></div>"
    return page
