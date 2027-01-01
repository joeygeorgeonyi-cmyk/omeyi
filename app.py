from flask import Flask, request, redirect, session, send_file, Response
import json, io, csv, base64
import datetime, os, sqlite3, urllib.parse, urllib.request, hashlib, secrets
from datetime import date, timedelta
try:	
    import psycopg2, psycopg2.extras
except: psycopg2 = None
app = Flask(__name__)
from shop_smart import smart_test, smart_schema, smart_profile as _smart_profile
app.add_url_rule("/smart-test", view_func=smart_test)
app.add_url_rule("/smart-schema", view_func=smart_schema)
def smart_profile():
    try:
        r = _smart_profile()
    except Exception as e:
        if getattr(e, "code", None) != 404:
            raise
        r = ("Not Found", 404)
    status = r[1] if isinstance(r, tuple) and len(r) > 1 else getattr(r, "status_code", 200)
    if status == 404:
        return (f"<div style='font-family:system-ui;padding:20px'>"
                f"<h2>Smart Profile</h2>"
                f"<p>Route works. shop_smart returned 404 for this user.</p>"
                f"<p>username: {session.get('username')}<br>"
                f"role: {session.get('role')}<br>"
                f"shop_id: {session.get('shop_id')}<br>"
                f"name: {session.get('name')}</p>"
                f"<a href='/shop'>Back to Shop</a></div>"), 200
    return r
app.add_url_rule("/smart-profile", view_func=smart_profile, methods=["GET", "POST"])
app.add_url_rule("/smart-profile", view_func=smart_profile, methods=["GET", "POST"])
@app.route('/logo.jpg')
def logo():
    return send_file('IMG-20261203-WA4288.jpg', mimetype='image/jpeg')
def _png_icon(filename, size):
    from PIL import Image
    img = Image.open(filename).convert('RGB').resize((size, size))
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')
@app.route('/favicon.jpg')
def favicon():
    return send_file('IMG-20261218-WA4468.jpg', mimetype='image/jpeg')
@app.route('/icon-192.png')
def icon192():
    return _png_icon('IMG-20261218-WA1332.jpg', 192)
@app.route('/icon-512.png')
def icon512():
    return _png_icon('IMG-20261218-WA4468.jpg', 512)
@app.route('/manifest.json')
def manifest():
    data = {"name": "Omeyi Shop Manager", "short_name": "Omeyi Shop", "start_url": "/", "display": "standalone", "background_color": "#ffffff", "theme_color": "#0f5132", "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"}, {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
    return app.response_class(json.dumps(data), mimetype='application/json')
@app.route('/.well-known/assetlinks.json')
def assetlinks():
    return Response(json.dumps([{"relation":["delegate_permission/common.handle_all_urls"],"target":{"namespace":"android_app","package_name":"com.omeyishop.app","sha256_cert_fingerprints":["38:CB:8F:54:6F:2A:84:C9:6E:3A:A3:F6:42:88:7A:CF:30:B2:3E:21:10:67:11:D6:F7:EE:50:7D:BA:43:94:C5"]}}]), mimetype='application/json')
@app.route('/sw.js')
def sw():
    return ("self.addEventListener('fetch',function(e){});", 200, {'Content-Type':'application/javascript'})
@app.after_request

def inject_logo(response):
    if response.mimetype != "text/html":
        return response
    try:
        h = response.get_data(as_text=True)
        favicon_link = '<link rel="icon" href="/favicon.jpg">'
        favicon_link += '<link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#0f5132">'
        favicon_link += '<script>navigator.serviceWorker&&navigator.serviceWorker.register("/sw.js")</script>'
        h2 = h.replace('</head>', favicon_link + '</head>', 1) if ('</head>' in h) else (favicon_link + h)       
        h2=h2.replace('</body>',"""<script>function nf(e){var f=e.form;if(!f)return;var a=[].slice.call(f.querySelectorAll('input:not([type=hidden]):not([type=checkbox]),select,textarea')).filter(function(x){return !x.disabled&&x.offsetParent!==null});var i=a.indexOf(e);if(i<a.length-1)a[i+1].focus();else f.submit()}document.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.form&&e.target.tagName!=='TEXTAREA'){e.preventDefault();nf(e.target)}});document.addEventListener('change',function(e){if(e.target.tagName==='SELECT'||e.target.type==='date')nf(e.target)});document.addEventListener('input',function(e){if(e.target.maxLength>0&&e.target.value.length>=e.target.maxLength)nf(e.target)});</script></body>""",1)
        response.set_data(h2)
    except Exception:
        pass
    return response

def parse_date(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except:
        return datetime.date.today()

app.secret_key = os.environ.get("SECRET_KEY", "omeyi-secret-key")
DATABASE_URL = os.environ.get("DATABASE_URL")
DB = "shop.db"
APP_URL = "https://omeyi.onrender.com"
REFERRAL_ENABLED = False
SUB_GRACE_DAYS = 3
PAYMENT_BANK = "Opay"; PAYMENT_ACCOUNT = "8037372296"; PAYMENT_NAME = "Joseph George"
PRICE_NOTICE = "(Prices may be reviewed at any time)"
SUPERADMIN_USERNAME = "superadmin"
SUPERADMIN_DEFAULT_PASSWORD = "omeyi123"
SUPERADMIN_RESET_KEY = os.environ.get("SUPERADMIN_RESET_KEY", "omeyi-reset-2026")
DEFAULT_PLANS = [{"name":"Monthly","amount":5000,"days":30},{"name":"Quarterly","amount":13000,"days":90},{"name":"Yearly","amount":45000,"days":365}]
LOSS_REASONS = ["Expiry","Broken Seal/Others","Broken Bottles","Damaged","Inferior Products"]
DEBTOR_REASONS = ["Regular/Loyal Customers","Failed POS Transactions","Network Problem","Cut Price","Bonanza","Others"]
TIMELINES = ["1-3 days","4-7 days","8-10 days","10-14 days"]

class PGWrapper:
    def __init__(self, conn): self.conn = conn
    def cursor(self): return PGCursor(self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor))
    def commit(self): return self.conn.commit()
    def close(self): return self.conn.close()
    def execute(self, sql, params=()):
        cur=self.cursor(); cur.execute(sql, params); return cur

class PGCursor:
    def __init__(self, cur): self.cur=cur
    def execute(self, sql, params=()):
        sql=sql.replace("?","%s").replace("INTEGER PRIMARY KEY","SERIAL PRIMARY KEY")
        return self.cur.execute(sql, params)
    def fetchone(self): return self.cur.fetchone()
    def fetchall(self): return self.cur.fetchall()
    def close(self): return self.cur.close()

def get_db():
    if DATABASE_URL and psycopg2:
        c=psycopg2.connect(DATABASE_URL, sslmode='require'); c.autocommit=True; return PGWrapper(c)
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def hash_pw(pw):
    return hashlib.sha256(str(pw or '').encode()).hexdigest()
def check_pw(plain, stored):
    if not stored: return False
    if str(stored).startswith('sha256:'):
        return secrets.compare_digest(str(stored)[7:], hash_pw(plain))
    return secrets.compare_digest(str(stored), str(plain))
def is_hashed(v):
    return str(v or '').startswith('sha256:')
def store_pw(pw):
    return 'sha256:'+hash_pw(pw)

def make_referral_code(shop_name, shop_id):
    base = ''.join([c for c in (shop_name or 'OMEYI').upper() if c.isalnum()])[:6] or 'OMEYI'
    return f"{base}-{shop_id}"

def get_shop_by_referral_code(code):
    try:
        conn = get_db()
        r = conn.execute("SELECT * FROM shops WHERE referral_code=?", (str(code or '').strip().upper(),)).fetchone()
        return r
    except:
        return None

def safe(row,*names):
    d=dict(row) if row is not None else {}
    for n in names:
        if n in d and d[n] is not None:
            return d[n]
    return 0

def account_type(sid):
    try:
        conn=get_db()
        r=conn.execute("SELECT access_type FROM shops WHERE id=?",(sid,)).fetchone()
        t=str(safe(r,'access_type') or 'operations').lower()
        if t=='dual': t='operations'
        return t if t in ['premium','operations','multi-branch'] else 'operations'
    except:
        return 'operations'

def is_premium_shop(sid):
    return account_type(sid)=='premium'

def is_operations_shop(sid):
    return account_type(sid)=='operations'

def is_multibranch_shop(sid):
    return account_type(sid)=='multi-branch'
def today_str(): return datetime.date.today().isoformat()
def cur_branch_id():
    bid=int(session.get('branch_id') or 0)
    if bid: return bid
    try:
        b=get_db().execute("SELECT id FROM branches WHERE shop_id=? ORDER BY is_main DESC,id LIMIT 1",(session.get('shop_id'),)).fetchone()
        return int(b['id']) if b else 0
    except: return 0
def view_branch_id():
    if session.get('role')=='owner':
        v=session.get('view_branch_id')
        if v=='all': return 0
        if v: return int(v)
    return cur_branch_id()
@app.route('/set_branch/<int:bid>')
def set_branch(bid):
    if session.get('role')=='owner':
        session['view_branch_id']='all' if bid==0 else bid
    return redirect(request.referrer or url_for('dashboard'))
def display_role(r): return {'owner':'MD/CEO','manager':'Manager','sales':'Salesperson','operations':'Operations','admin':'Admin','superadmin':'Super Admin'}.get(r,r or '')
def fmt(n):
    try: return f"₦{float(n or 0):,.0f}"
    except: return "₦0"

def get_superadmin_password():
    try:
        conn = get_db()
        conn.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")
        conn.commit()
        r = conn.execute("SELECT value FROM app_settings WHERE key='superadmin_password'").fetchone()
        if r and r["value"]:
            return r["value"]
    except Exception:
        pass
    return SUPERADMIN_DEFAULT_PASSWORD

def set_superadmin_password(new_pw):
    conn = get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")
    conn.commit()
    try:
        conn.execute("INSERT INTO app_settings (key, value) VALUES (?, ?)", ('superadmin_password', new_pw))
        conn.commit()
    except Exception:
        conn.execute("UPDATE app_settings SET value=? WHERE key='superadmin_password'", (new_pw,))
        conn.commit()
    return True

def get_plans():
    conn=get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS subscription_plans (name TEXT PRIMARY KEY, amount REAL, days INTEGER)")
    conn.commit()
    try:
        rows=conn.execute("SELECT name, amount, days FROM subscription_plans").fetchall()
        if rows:
            seen = {}
            for r in rows:
                seen[r["name"]] = {"name":r["name"],"amount":float(r["amount"]),"days":int(r["days"])}
            order = ["Monthly", "Quarterly", "Yearly"]
            result = [seen[n] for n in order if n in seen]
            for n, v in seen.items():
                if n not in order:
                    result.append(v)
            return result
    except:
        pass
    return DEFAULT_PLANS

def stock_remaining(sid, item):
    conn=get_db()
    p=conn.execute("SELECT COALESCE(SUM(qty),0) as q FROM purchases WHERE shop_id=? AND item=?",(sid,item)).fetchone()
    s=conn.execute("SELECT COALESCE(SUM(qty),0) as q FROM sales WHERE shop_id=? AND item=?",(sid,item)).fetchone()
    return float(safe(p,'q'))-float(safe(s,'q'))

def wa_link(phone,msg):
    phone="".join([c for c in str(phone or "") if c.isdigit()])
    if phone.startswith("0"): phone="234"+phone[1:]
    return f"https://wa.me/{phone}?text={urllib.parse.quote(msg)}"
SB_KEY="sb_publishable_pgPJp0gze28AL-LCahY2og_dDas8MZs"
def notify_connect(title,body):
    try:
        data=json.dumps({"source":"Shop","title":title,"body":body,"shop_id":str(session.get("shop_id") or "")}).encode()        
        req=urllib.request.Request("https://bilmykkgyhjryfbvzdrc.supabase.co/rest/v1/app_notifications",data=data,headers={"apikey":SB_KEY,"Authorization":"Bearer "+SB_KEY,"Content-Type":"application/json","Prefer":"return=minimal"},method="POST")        
        urllib.request.urlopen(req,timeout=5)
    except: pass
@app.route("/test_notify")
def test_notify():
    try:
        data=json.dumps({"source":"Shop","title":"Test","body":"hello","shop_id":str(session.get("shop_id") or "")}).encode()        
        req=urllib.request.Request("https://bilmykkgyhjryfbvzdrc.supabase.co/rest/v1/app_notifications",data=data,headers={"apikey":SB_KEY,"Authorization":"Bearer "+SB_KEY,"Content-Type":"application/json","Prefer":"return=minimal"},method="POST")
        r=urllib.request.urlopen(req,timeout=5)
        return "OK "+str(r.status)
    except Exception as e:
        return "ERROR "+str(e)+" "+e.read().decode() if hasattr(e,"read") else "ERROR "+str(e)
def shop_contacts(sid):
    conn=get_db()
    try:
        r=conn.execute("SELECT md_phone, manager_phone FROM shop_settings WHERE shop_id=?",(sid,)).fetchone()
        if r: return dict(r)
    except: pass
    return {"md_phone":"","manager_phone":""}

def upsert_settings(sid, md, mg):
    conn=get_db()
    try: conn.execute("INSERT INTO shop_settings (shop_id, md_phone, manager_phone) VALUES (?,?,?)",(sid,md,mg))
    except: conn.execute("UPDATE shop_settings SET md_phone=?, manager_phone=? WHERE shop_id=?",(md,mg,sid))
    conn.commit()

def period_start(period):
    t=datetime.date.today()
    if period=='today': return t.isoformat()
    if period=='week': return (t-datetime.timedelta(days=7)).isoformat()
    if period=='month': return (t-datetime.timedelta(days=30)).isoformat()
    if period=='quarter': return (t-datetime.timedelta(days=90)).isoformat()
    if period=='year': return (t-datetime.timedelta(days=365)).isoformat()
    return '0000-01-01'

def period_totals(rows, date_field='date'):
    t=datetime.date.today()
    def s(days): return sum(float(safe(r,'total') or safe(r,'amount') or 0) for r in rows if str(safe(r,date_field) or '') >= (t-datetime.timedelta(days=days)).isoformat())
    return {"today":s(0),"week":s(7),"month":s(30),"quarter":s(90),"year":s(365)}

@app.before_request
def subscription_lock():
    if session.get('role')=='superadmin' or not session.get('shop_id'): return None
    path=request.path
    if not REFERRAL_ENABLED and path.startswith(('/request-withdrawal','/approve-withdrawal','/reject-withdrawal')): return "Not found",404
    if path in ['/','/signup','/logout','/change-password'] or path.startswith('/subscription') or path.startswith('/superadmin'): return None
    if path.endswith(('.jpg','.png','.json','.js')): return None
    try:
        s=get_db().execute("SELECT sub_expiry FROM shops WHERE id=?",(session.get('shop_id'),)).fetchone()
        exp=datetime.date.fromisoformat(str(safe(s,'sub_expiry') or '')[:10])
    except: return None
    overdue=(datetime.date.today()-exp).days
    if overdue<=0: return None
    mutating_get=path.startswith(('/settle_','/toggle-','/delete-','/approve-','/reject-','/reset_demo','/set_branch'))
    if overdue<=SUB_GRACE_DAYS and request.method=='GET' and not mutating_get: return None
    grace_note=f"Read-only grace period: {SUB_GRACE_DAYS-overdue} day(s) left." if overdue<=SUB_GRACE_DAYS else "Grace period has ended."
    return f"<h2 style='text-align:center;margin-top:100px'>Subscription Expired</h2><p style='text-align:center'>Your subscription ended on {exp}. {grace_note}</p><p style='text-align:center'><a href='/subscription'>Pay / Renew</a> | <a href='/shop'>View Shop</a> | <a href='/logout'>Logout</a></p>",403
def sub_banner(shop_id):
    try:
        conn=get_db()
        s=conn.execute("SELECT * FROM shops WHERE id=?",(shop_id,)).fetchone()
        if not s: return ""
        exp=str(safe(s,'sub_expiry') or '')
        if not exp: return ""
        try:
            dd=datetime.datetime.strptime(exp[:10], "%Y-%m-%d").date()
            left=(dd - datetime.date.today()).days
        except: return ""
        if left < 0:
            return f"<div class='card' style='background:#fee2e2;border:2px solid #dc2626'><b>SUBSCRIPTION EXPIRED {abs(left)} days ago.</b><br>Please pay to continue. <a href='/subscription'>Pay Now</a></div>"
        if left <= 7:
            return f"<div class='card' style='background:#fef3c7;border:2px solid #f59e0b'><b>Subscription expires in {left} days - {exp[:10]}.</b><br>Please pay soon. <a href='/subscription'>Pay Now</a></div>"
        if left <= 14:
            return f"<div class='card' style='background:#dbeafe'><b>Subscription: {left} days left - expires {exp[:10]}.</b> <a href='/subscription'>View Plans</a></div>"
        return f"<div class='card'><b>Subscription Active:</b> {left} days left - expires {exp[:10]}</div>"
    except: return ""

DEMO_SHOP_NAME = "DEMO SHOP - For Marketers Only"
def ensure_demo_shop():
    try:
        conn=get_db()
        conn.execute("CREATE TABLE IF NOT EXISTS shops (id INTEGER PRIMARY KEY, name TEXT, admin_user TEXT, admin_pass TEXT, is_active INTEGER DEFAULT 1, sub_expiry TEXT)")
        conn.commit()
        r=conn.execute("SELECT * FROM shops WHERE name=?",(DEMO_SHOP_NAME,)).fetchone()
        if r: return int(r["id"])
        exp=(datetime.date.today()+datetime.timedelta(days=365)).isoformat()
        conn.execute("INSERT INTO shops (name, admin_user, admin_pass, is_active, sub_expiry) VALUES (?,?,?,?,?)",(DEMO_SHOP_NAME, "demo_md", store_pw("demo1234"), 1, exp))
        conn.commit()
        sid=conn.execute("SELECT id FROM shops WHERE name=?",(DEMO_SHOP_NAME,)).fetchone()["id"]
        for u,p,role,nm in [("demo_md","demo1234","owner","Demo MD"),("demo_manager","demo1234","manager","Demo Manager"),("demo_sales","demo1234","sales","Demo Sales")]:
            try: conn.execute("INSERT INTO users (shop_id, username, password, role, name, must_change, pwd_changed_at) VALUES (?,?,?,?,?,0,?)",(sid,u,store_pw(p),role,nm,today_str()))
            except: pass
        conn.commit()
        return int(sid)
    except: return 0

def init_db():
    conn=get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS shops (id INTEGER PRIMARY KEY, name TEXT, admin_user TEXT, admin_pass TEXT, is_active INTEGER DEFAULT 1, sub_expiry TEXT)")
    try:
        conn.execute("ALTER TABLE shops ADD COLUMN sub_expiry TEXT")
        conn.commit()
    except:
        pass
    # === OMEYI STEP 1: NEW COLUMNS FOR SIGNUP ===
    for col in [
        "shop_type TEXT DEFAULT ''",
        "phone TEXT DEFAULT ''",
        "trial_days INTEGER DEFAULT 3",
        "is_trial INTEGER DEFAULT 0",
        "referral_code TEXT DEFAULT ''",
        "referred_by_shop_id INTEGER DEFAULT 0",
        "referred_by_code TEXT DEFAULT ''",
        "access_type TEXT DEFAULT 'dual'",
        "max_branches INTEGER DEFAULT 1"
        
    ]:
        try: conn.execute(f"ALTER TABLE shops ADD COLUMN {col}")
        except: pass
    conn.commit()

    # === OMEYI STEP 1: REFERRAL TABLES ===
    conn.execute("CREATE TABLE IF NOT EXISTS referrals (id INTEGER PRIMARY KEY, referrer_shop_id INTEGER, referred_shop_id INTEGER, referred_shop_name TEXT, plan TEXT, status TEXT DEFAULT 'Pending', date TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS referral_earnings (id INTEGER PRIMARY KEY, referrer_shop_id INTEGER, referred_shop_id INTEGER, amount REAL, stage TEXT, status TEXT DEFAULT 'Available', date TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS referral_withdrawals (id INTEGER PRIMARY KEY, shop_id INTEGER, amount REAL, bank TEXT, account TEXT, name TEXT, status TEXT DEFAULT 'Pending', date TEXT)")
    conn.commit()
    conn.execute("CREATE TABLE IF NOT EXISTS branches (id INTEGER PRIMARY KEY, shop_id INTEGER, name TEXT, address TEXT DEFAULT '', phone TEXT DEFAULT '', is_main INTEGER DEFAULT 0, status TEXT DEFAULT 'Active', date TEXT DEFAULT '')")
    conn.commit()


    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, shop_id INTEGER, username TEXT UNIQUE, password TEXT, role TEXT, name TEXT, must_change INTEGER DEFAULT 1, pwd_changed_at TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY, shop_id INTEGER, item TEXT, qty REAL, price REAL, cost_price REAL DEFAULT 0, selling_price REAL DEFAULT 0, total REAL DEFAULT 0, created_by TEXT DEFAULT '', created_by_role TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS purchases (id INTEGER PRIMARY KEY, shop_id INTEGER, item TEXT, qty REAL, price REAL, cost_price REAL DEFAULT 0, selling_price REAL DEFAULT 0, total REAL DEFAULT 0, expiry_date TEXT DEFAULT '', min_stock REAL DEFAULT 0, max_stock REAL DEFAULT 0, created_by TEXT DEFAULT '', created_by_role TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS debtors (id INTEGER PRIMARY KEY, shop_id INTEGER, name TEXT, amount REAL, phone TEXT DEFAULT '', item TEXT DEFAULT '', reason TEXT DEFAULT '', status TEXT DEFAULT 'Owing', timeframe TEXT DEFAULT '', paid_amount REAL DEFAULT 0, created_by TEXT DEFAULT '', created_by_role TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS creditors (id INTEGER PRIMARY KEY, shop_id INTEGER, name TEXT, amount REAL, phone TEXT DEFAULT '', item TEXT DEFAULT '', reason TEXT DEFAULT '', status TEXT DEFAULT 'Owing', timeframe TEXT DEFAULT '', paid_amount REAL DEFAULT 0, created_by TEXT DEFAULT '', created_by_role TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS losses (id INTEGER PRIMARY KEY, shop_id INTEGER, item TEXT, amount REAL, note TEXT DEFAULT '', reason TEXT DEFAULT '', created_by TEXT DEFAULT '', created_by_role TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, shop_id INTEGER, item TEXT, amount REAL, note TEXT DEFAULT '', created_by TEXT DEFAULT '', created_by_role TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY, shop_id INTEGER, type TEXT, title TEXT, amount REAL DEFAULT 0, note TEXT DEFAULT '', items TEXT DEFAULT '', status TEXT DEFAULT 'Pending', owner_feedback TEXT DEFAULT '', created_by TEXT DEFAULT '', created_by_role TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY, shop_id INTEGER, period TEXT, period_label TEXT, summary TEXT DEFAULT '', status TEXT DEFAULT 'Submitted', manager_remark TEXT DEFAULT '', owner_remark TEXT DEFAULT '', created_by TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS alert_requests (id INTEGER PRIMARY KEY, shop_id INTEGER, alert_item TEXT DEFAULT '', alert_type TEXT DEFAULT '', manager_message TEXT DEFAULT '', status TEXT DEFAULT 'Pending', owner_remark TEXT DEFAULT '', created_by TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS shop_settings (shop_id INTEGER PRIMARY KEY, md_phone TEXT DEFAULT '', manager_phone TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS subscription_plans (name TEXT, amount REAL, days INTEGER)")
    conn.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS business_news (id INTEGER PRIMARY KEY, category TEXT DEFAULT 'General', title TEXT DEFAULT '', body TEXT DEFAULT '', date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS edit_history (id INTEGER PRIMARY KEY, shop_id INTEGER, entry_type TEXT, entry_id INTEGER, old_value TEXT, new_value TEXT, edited_by TEXT, edited_by_role TEXT, reason TEXT, date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS edit_requests (id INTEGER PRIMARY KEY, shop_id INTEGER, entry_type TEXT, entry_id INTEGER, field_name TEXT, old_value TEXT, requested_value TEXT, reason TEXT, status TEXT DEFAULT 'Pending', created_by TEXT, created_by_role TEXT, date TEXT DEFAULT '', owner_feedback TEXT DEFAULT '')")
    for col in ["is_sponsored INTEGER DEFAULT 0","sponsor_name TEXT DEFAULT ''","sponsor_logo TEXT DEFAULT ''","sponsor_url TEXT DEFAULT ''","sponsor_link TEXT DEFAULT ''","sponsor_phone TEXT DEFAULT ''","sponsor_photo TEXT DEFAULT ''","sponsor_image TEXT DEFAULT ''","sponsor_website TEXT DEFAULT ''","sponsor_email TEXT DEFAULT ''","sponsor_address TEXT DEFAULT ''","sponsor_description TEXT DEFAULT ''","sponsor_tagline TEXT DEFAULT ''","sponsor_contact TEXT DEFAULT ''","sponsor_phone_call TEXT DEFAULT ''","sponsor_phone_whatsapp TEXT DEFAULT ''","promo_code TEXT DEFAULT ''","price_text TEXT DEFAULT ''","ad_fee REAL DEFAULT 0","start_date TEXT DEFAULT ''","end_date TEXT DEFAULT ''"]:
        try:
            conn.execute(f"ALTER TABLE business_news ADD COLUMN IF NOT EXISTS {col}")
            conn.commit()
        except:
            conn.rollback()
    for tbl in ["sales","purchases","debtors","creditors","losses","expenses","requests","submissions","alert_requests"]:
        try: conn.execute(f"ALTER TABLE {tbl} ADD COLUMN branch_id INTEGER DEFAULT 0")
        except: pass
    conn.commit()
    # old records with branch 0 belong to Main branch
    try:
        for sh in conn.execute("SELECT id FROM shops").fetchall():
            mb=conn.execute("SELECT id FROM branches WHERE shop_id=? ORDER BY is_main DESC,id LIMIT 1",(sh['id'],)).fetchone()
            if mb:
                for tbl in ["sales","purchases","debtors","creditors","losses","expenses","requests","submissions","alert_requests"]:
                    try: conn.execute(f"UPDATE {tbl} SET branch_id=? WHERE shop_id=? AND (branch_id IS NULL OR branch_id=0)",(mb['id'],sh['id']))
                    except: pass
        conn.commit()
    except: pass

    for col in ["must_change INTEGER DEFAULT 1","pwd_changed_at TEXT DEFAULT ''","branch_id INTEGER DEFAULT 0"]:
        try: conn.execute(f"ALTER TABLE users ADD COLUMN {col}")
        except: pass
    for col in ["receipt_name TEXT DEFAULT ''","receipt_type TEXT DEFAULT ''","receipt_data TEXT DEFAULT ''"]:
        try: conn.execute(f"ALTER TABLE purchases ADD COLUMN {col}")
        except: pass
    conn.commit()

           # === MULTI-BRANCH STEP 1: branch_id on all records ===
    for tbl in ["sales","purchases","expenses","losses","debtors","creditors","requests","submissions","alert_requests"]:
        try: conn.execute(f"ALTER TABLE {tbl} ADD COLUMN branch_id INTEGER DEFAULT 0")
        except: pass
    try: conn.execute("ALTER TABLE branches ADD COLUMN branch_type TEXT DEFAULT 'premium'")
    except: pass
    conn.commit()
       # === MULTI-BRANCH STEP 2: Main Branch for every shop ===
    try:
        for s in conn.execute("SELECT id, name FROM shops").fetchall():
            b = conn.execute("SELECT id FROM branches WHERE shop_id=? ORDER BY is_main DESC, id LIMIT 1", (s["id"],)).fetchone()
            if not b:
                conn.execute("INSERT INTO branches (shop_id, name, is_main, status, date) VALUES (?,?,1,'Active',?)", (s["id"], "Main Branch", today_str()))
                b = conn.execute("SELECT id FROM branches WHERE shop_id=? ORDER BY id DESC LIMIT 1", (s["id"],)).fetchone()
            bid = b["id"]
            for tbl in ["sales","purchases","expenses","losses","debtors","creditors","requests","submissions","alert_requests"]:
                conn.execute(f"UPDATE {tbl} SET branch_id=? WHERE shop_id=? AND (branch_id IS NULL OR branch_id=0)", (bid, s["id"]))
            conn.execute("UPDATE users SET branch_id=? WHERE shop_id=? AND role!='owner' AND (branch_id IS NULL OR branch_id=0)", (bid, s["id"]))
        conn.commit()
    except Exception as e:
        print("BRANCH STEP2 ERROR:", e)


    conn.commit(); conn.close()
init_db()
ensure_demo_shop()

def blocked_msg(m="You are not allowed to post this."): return f"{m} <a href='/shop'>Go Back</a>"
STYLE="""<style>*{box-sizing:border-box}body{font-family:'Segoe UI',Arial,sans-serif;margin:0;background:#eaf0f7;color:#1e293b;padding-bottom:40px}.top{background:linear-gradient(135deg,#0b3d91,#0b5ed7 55%,#0ea5e9);color:#fff;padding:18px 16px;border-bottom:4px solid #f59e0b}.top a{color:#fde68a;font-weight:700}.omeyi{font-size:12px;color:#bfdbfe;margin:0;letter-spacing:3px;text-transform:uppercase;font-weight:800}h1{font-size:24px;margin:6px 0 2px}.sub{color:#dbeafe;font-size:13px;margin:0}.wrap{padding:0 12px 30px;max-width:960px;margin:auto}.card{background:#fff;padding:16px;border-radius:16px;margin-bottom:14px;box-shadow:0 4px 14px rgba(11,61,145,.10);border:1px solid #dbeafe}label{font-size:12px;font-weight:800;color:#0b3d91;text-transform:uppercase}input,select,textarea{padding:12px;margin:6px 0 11px;width:100%;border:1.5px solid #cbd5e1;border-radius:10px;font-size:14px;background:#f8fafc}button{padding:13px;background:#0b3d91;color:#fff;border:none;border-radius:11px;cursor:pointer;width:100%;font-weight:800;min-height:52px;font-size:16px;margin-top:16px}button.green{background:#16a34a}button.orange{background:#ea580c}button.blue{background:#0b5ed7}button.red{background:#dc2626}button.small{padding:8px 11px;width:auto;font-size:12px}table{width:100%;border-collapse:collapse}th{background:#0b3d91;color:#fff;padding:11px 8px;font-size:11px;text-align:left}td{padding:11px 8px;font-size:13px;border-bottom:1px solid #e2e8f0}.section{font-size:18px;font-weight:900;margin:20px 2px 10px;color:#0b3d91}.muted{font-size:12px;color:#64748b}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px}.grid3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}.footer{text-align:center;color:#64748b;font-size:12px;padding:18px 0}.row-card{background:#fff;padding:13px;border-radius:12px;margin-bottom:9px;display:flex;justify-content:space-between;border-left:6px solid #0b5ed7}.meter{background:#e2e8f0;height:12px;border-radius:8px;overflow:hidden}.meter>div{background:linear-gradient(90deg,#0b3d91,#0ea5e9);height:12px}.logout{background:#dc2626!important}.pie{width:150px;height:150px;border-radius:50%;margin:auto}</style>"""
FOOTER='<div class="footer">© Omeyi • All Rights Reserved • Powered by Omeyi Blue</div>'
QR_IMG=f"https://api.qrserver.com/v1/create-qr-code/?size=48x48&data={APP_URL}"
def top(t, s=""):
    try:
        if session.get('branch_id') and session.get('role')!='owner':
            _b=get_db().execute("SELECT name FROM branches WHERE id=?",(session.get('branch_id'),)).fetchone()
            if _b: s=(s+" • " if s else "")+"🏢 "+_b['name']
    except: pass

    return f"""<div style='background:#1E6BFF; padding:16px 10px 16px 10px; border-radius:16px; text-align:center; margin-bottom:14px;'>
        <div style='background:white; width:62px; height:62px; border-radius:50%; margin:0 auto; display:flex; align-items:center; justify-content:center; overflow:hidden;'>
            <img src='/logo.jpg' style='width:52px; height:52px; object-fit:contain;'>
        </div>
    
        <div style='color:#D6E4FF; font-size:13px; margin-top:2px;'>{s if s else 'Your Shop, Simplified.'}</div>
        <div style='color:white; font-size:15px; font-weight:bold; margin-top:10px; border-top:1px solid rgba(255,255,255,0.3); padding-top:10px;'>{t}</div>
    </div>"""

def end(): return "</div>"+FOOTER
def logout_bar(): return branch_bar()+"""<div class="card" style="display:flex;gap:10px"><a href="/change-password" style="flex:1"><button class="blue">🔑 Change Password</button></a><a href="/logout" style="flex:1"><button class="logout">🚪 LOGOUT</button></a></div>"""
def branch_bar():
    if session.get('role')!='owner': return ''
    conn=get_db()
    rows=conn.execute("SELECT id,name FROM branches WHERE shop_id=? ORDER BY id",(session.get('shop_id'),)).fetchall()
    conn.close()
    cur=view_branch_id()
    links=f'<a href="/set_branch/0">{"<b>All Branches</b>" if cur==0 else "All Branches"}</a>'
    for r in rows:
        links+=f' | <a href="/set_branch/{r["id"]}">{"<b>"+r["name"]+"</b>" if cur==r["id"] else r["name"]}</a>'
    return f'<div class="card">View: {links}</div>'

def needs_pwd_change(r):
    if not r: return False
    if int(safe(r,'must_change') or 0)==1: return True
    try:
        d=safe(r,'pwd_changed_at')
        if not d: return True
        dt=datetime.date.fromisoformat(str(d)[:10])
        return (datetime.date.today()-dt).days>=90
    except: return False

def get_superadmin_password():
    try:
        conn = get_db()
        conn.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")
        conn.commit()
        r = conn.execute("SELECT value FROM app_settings WHERE key='superadmin_password'").fetchone()
        if r and r["value"]:
            return r["value"]
    except Exception:
        pass
    return store_pw(SUPERADMIN_DEFAULT_PASSWORD)

def set_superadmin_password(new_pw):
    conn = get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")
    conn.commit()
    hashed = store_pw(new_pw)
    try:
        conn.execute("INSERT INTO app_settings (key, value) VALUES (?, ?)", ('superadmin_password', hashed))
        conn.commit()
    except Exception:
        conn.execute("UPDATE app_settings SET value=? WHERE key='superadmin_password'", (hashed,))
        conn.commit()
    return True

@app.route("/signup", methods=["GET", "POST"])
def signup():
    ref_code = request.args.get('ref', '') or request.form.get('ref_code', '')
    ref_code = str(ref_code).strip().upper()
    if not REFERRAL_ENABLED: ref_code = ""

    if request.method == "POST":
        shop_name = request.form.get("shop_name", "").strip()
        owner_name = request.form.get("owner_name", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "").strip()
        shop_type = request.form.get("shop_type", "").strip()
        trial_days = request.form.get("trial_days", "3")
        try: trial_days = int(trial_days)
        except: trial_days = 3
        if trial_days not in [3, 7]:
            trial_days = 3

        # Basic validation
        if not shop_name or not owner_name or not phone or not password:
            return STYLE + top("Signup Failed", "") + "<div class='card'><p>Please fill all fields.</p><a href='/signup'>Go Back</a></div>" + end()

        conn = get_db()

        # === ONE PHONE = ONE SHOP CHECK ===
        try:
            existing = conn.execute("SELECT * FROM shops WHERE phone=?", (phone,)).fetchone()
        except:
            existing = None

        if existing:
            return STYLE + top("Already Registered", "") + f"""
            <div class='card' style='border:2px solid #dc2626'>
                <h3>⚠️ This phone number already has an Omeyi Shop.</h3>
                <p>One phone number = One Shop.</p>
                <p>Shop: <b>{safe(existing,'name')}</b></p>
                <p>If you want a second shop, or you forgot your shop details, please contact Super Admin:<br>
                <b>08138886829</b> | clientsupport.omeyi@gmail.com</p>
                <a href='/'>Go To Login</a>
            </div>""" + end()

        # === CHECK SHOP NAME DUPLICATE ===
        try:
            dup = conn.execute("SELECT * FROM shops WHERE name=?", (shop_name,)).fetchone()
        except:
            dup = None
        if dup:
            return STYLE + top("Signup Failed", "") + "<div class='card'><p>Shop name already exists. Please use another name.</p><a href='/signup'>Go Back</a></div>" + end()

        # === REFERRAL: Find Referrer ===
        referrer_id = 0
        referred_by_code = ""
        if ref_code:
            ref_shop = get_shop_by_referral_code(ref_code)
            if ref_shop:
                referrer_id = int(ref_shop["id"])
                referred_by_code = ref_code

        # === CREATE SHOP ===
        expiry = (datetime.date.today() + datetime.timedelta(days=trial_days)).isoformat()
        # admin_user = owner_name as login username, admin_pass = hashed password
        # We use shops table as before: admin_user / admin_pass
        conn.execute("INSERT INTO shops (name, admin_user, admin_pass, is_active, sub_expiry, shop_type, phone, trial_days, is_trial, referred_by_shop_id, referred_by_code) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (shop_name, owner_name, hash_pw(password), 1, expiry, shop_type, phone, trial_days, 1, referrer_id, referred_by_code))
        conn.commit()

        # Get new shop id + generate referral code for this new shop
        new_shop = conn.execute("SELECT * FROM shops WHERE phone=?", (phone,)).fetchone()
        new_id = int(new_shop["id"])
        my_code = make_referral_code(shop_name, new_id)
        conn.execute("UPDATE shops SET referral_code=? WHERE id=?", (my_code, new_id))
        conn.commit()

        # === SAVE REFERRAL RECORD ===
        if referrer_id and referrer_id != new_id:
            conn.execute("INSERT INTO referrals (referrer_shop_id, referred_shop_id, referred_shop_name, plan, status, date) VALUES (?,?,?,?,?,?)",
                         (referrer_id, new_id, shop_name, 'Trial', 'Pending', today_str()))
            conn.commit()

        return STYLE + top("Welcome to Omeyi!", "") + f"""
        <div class='card' style='text-align:center;border:2px solid #16a34a'>
            <h3>✅ Shop Created!</h3>
            <p><b>{shop_name}</b> — {shop_type}</p>
            <p>Your <b>{trial_days} Days Free Trial</b> started today.</p>
            <p>Expires: <b>{expiry}</b></p>
            <p>Login with:<br>Username: <b>{owner_name}</b><br>Password: (the one you created)</p>
            <a href='/'><button class='green'>Go To Login</button></a>
        </div>""" + end()

    # GET — Show Form
    ref_note = ""
    if ref_code:
        ref_shop = get_shop_by_referral_code(ref_code)
        if ref_shop:
            ref_note = f"<div class='card' style='background:#dcfce7;border:2px solid #16a34a'><b>🎉 You were invited by {safe(ref_shop,'name')}!</b><br><span class='muted'>Referral Code: {ref_code} applied.</span></div>"

    return STYLE + top("Create Your Omeyi Shop", "Free Trial — No Payment Now") + f"""
    {ref_note}
    <div class='card'><h3>Create Shop</h3>
    <form method='POST'>
        <input type='hidden' name='ref_code' value='{ref_code}'>
        <label>Shop Name</label><input name='shop_name' placeholder='e.g. Chidi Chemist' required>
        <label>Your Name (Owner)</label><input name='owner_name' placeholder='e.g. Chidi Okafor' required>
        <label>Phone Number (One Phone = One Shop)</label><input name='phone' placeholder='e.g. 0803...' required>
        <label>Password</label><input name='password' type='password' required>
        <label>Shop Type</label>
        <select name='shop_type' required>
            <option value=''>-- Select Shop Type --</option>
            <option>Chemist</option>
            <option>Provision</option>
            <option>Supermarket</option>
            <option>Cosmetics</option>
            <option>Bakery</option>
            <option>Water</option>
            <option>Others</option>
        </select>
        <label>Choose Trial</label>
        <select name='trial_days'>
            <option value='3'>3 Days Free Trial</option>
            <option value='7'>7 Days Free Trial</option>
        </select>
        <button class='green'>Create My Shop — Start Free Trial</button>
    </form></div>
    <div class='card' style='text-align:center'><span class='muted'>Already have a shop? <a href='/'>Login</a></span></div>
    """ + end()


@app.route("/", methods=["GET","POST"])
def login():
    try: ensure_demo_shop()
    except: pass
    conn=get_db()
    if request.method=="POST":
        u=request.form.get("username","").strip()
        p=request.form.get("password","").strip()
        selected_shop=request.form.get("shop_id","").strip()
        if u==SUPERADMIN_USERNAME and check_pw(p, get_superadmin_password()):
            session.update(role="superadmin",username="superadmin",shop_id=0,name="Super Admin")
            return redirect("/superadmin")
        if not selected_shop:
            return STYLE+top("Login","Choose Your Shop / Company")+f"<div class='card'><h3>⛔ Select Your Shop First</h3><p>Please select your Shop / Company before you login.</p><a href='/'>Go Back</a></div>"+end()
        r=conn.execute("SELECT * FROM users WHERE username=? AND shop_id=?",(u,selected_shop)).fetchone()
        if r and not check_pw(p, safe(r,'password')):
            r=None
        if r:
            if r and not is_hashed(safe(r,'password')):
                try: conn.execute("UPDATE users SET password=? WHERE id=?",(store_pw(p), r["id"])); conn.commit()
                except: pass
            sh=conn.execute("SELECT * FROM shops WHERE id=?",(r["shop_id"],)).fetchone()
            if sh and not sh["is_active"]:
                return STYLE+top("Shop OFF","")+f"<div class='card'><h3>⛔ Shop Subscription OFF</h3><p>Super Admin has put this shop OFF.</p><a href='/'>Go Back</a></div>"+end()
            session.update(role=("admin" if r["role"]=="operations" else r["role"]),actual_role=r["role"],username=r["username"],shop_id=r["shop_id"],name=r["name"],branch_id=int(safe(r,'branch_id') or 0),view_branch_id=int(safe(r,'branch_id') or 0))            
            if needs_pwd_change(r): return redirect("/change-password?first=1")
            return redirect("/shop")
        s2=conn.execute("SELECT * FROM shops WHERE id=? AND admin_user=?",(selected_shop,u)).fetchone()
        if s2 and not check_pw(p, safe(s2,'admin_pass')):
            s2=None
        if s2 and not is_hashed(safe(s2,'admin_pass')):
            try: conn.execute("UPDATE shops SET admin_pass=? WHERE id=?",(store_pw(p), s2["id"])); conn.commit()
            except: pass
        if s2:
            if not s2["is_active"]:
                return STYLE+top("Shop OFF","")+f"<div class='card'><h3>⛔ Shop Subscription OFF</h3><p>Super Admin has put this shop OFF.</p><a href='/'>Go Back</a></div>"+end()
            session.update(role="owner",username=u,shop_id=s2["id"],name=s2["name"],branch_id=0,view_branch_id='all')
            return redirect("/shop")
        return STYLE+top("Login","Wrong username or password for this shop")+f"<div class='card'><p>That username does not belong to the shop you selected. Staff of one shop cannot enter another shop. <a href='/'>Go Back</a></p></div>"+end()
    try: shops=conn.execute("SELECT * FROM shops WHERE is_active=1 ORDER BY name").fetchall()
    except: shops=[]
    opts="".join([f"<option value='{s['id']}'>{s['name']}</option>" for s in shops])
    show_admin = request.args.get('admin') == '1'
    forgot_link = "<div style='text-align:center;margin-top:12px'><a href='/superadmin-forgot-password' style='font-size:13px;color:#0b3d91;font-weight:700'>Super Admin Forgot Password?</a></div>" if show_admin else "<div style='text-align:center;margin-top:12px'><a href='/superadmin-forgot-password' style='font-size:1px;color:transparent;text-decoration:none;opacity:0'>&nbsp;</a></div>"
    return STYLE+top("login to manage your shop's daily business","Welcome to Omeyi")+f"""<div class='card' style='text-align:center'><img src='{QR_IMG}' style='width:40px;border-radius:12px;border:3px solid #fff'><p style='font-size:11px;margin:2px 0 0'><b>Scan to open Omeyi</b><br><span class='muted'>{APP_URL}</span></p></div><div class='card'><h3>Login</h3><form method='POST'><label>Select Shop (Staff Only)</label><select name='shop_id'><option value=''>-- Super Admin: Leave Empty --</option>{opts}</select><label>Username</label><input name='username' required><label>Password</label><input name='password' type='password' required><button>LOGIN</button></form></div><div class='card' style='font-size:13px;color:#666'><b>New Shop?</b> <a href='/signup' style='font-size:14px;font-weight:700'>Create New Shop — Start Free Trial</a><br><br><a href='/subscription' style='font-size:13px'>View Subscription Plans</a><br><br><span style='font-size:12px;color:#888'>Enquiry: 08138886829 | clientsupport.omeyi@gmail.com</span></div><div class='card' style='font-size:13px;color:#666'><details><summary style='cursor:pointer;font-weight:700;color:#0b3d91'>View Demo Login</summary><div style='margin-top:10px'>Shop: DEMO SHOP - For Marketers Only<br>MD: demo_md / demo1234<br>Manager: demo_manager / demo1234<br>Sales: demo_sales / demo1234</div></details></div>{forgot_link}"""+end()
@app.route("/superadmin-forgot-password", methods=["GET","POST"])
def superadmin_forgot_password():
    if request.method=="POST":
        key=request.form.get("reset_key","").strip()
        new_pw=request.form.get("new_password","").strip()
        confirm_pw=request.form.get("confirm_password","").strip()
        if key != SUPERADMIN_RESET_KEY:
            return STYLE+top("Reset Failed","")+ "<div class='card'><h3>Invalid Reset Key</h3><p>The reset key is not correct.</p><a href='/superadmin-forgot-password'>Go Back</a></div>"+end()
        if len(new_pw) < 6:
            return STYLE+top("Reset Failed","")+ "<div class='card'><h3>Password Too Short</h3><p>Password must be at least 6 characters.</p><a href='/superadmin-forgot-password'>Go Back</a></div>"+end()
        if new_pw != confirm_pw:
            return STYLE+top("Reset Failed","")+ "<div class='card'><h3>Passwords Do Not Match</h3><p>Please type the same password twice.</p><a href='/superadmin-forgot-password'>Go Back</a></div>"+end()
        set_superadmin_password(new_pw)
        return STYLE+top("Password Reset","")+ "<div class='card'><h3>Password Reset Successful</h3><p>You can now login as Super Admin with your new password.</p><a href='/'>Go To Login</a></div>"+end()
    # FIXED: notice under Reset Password button removed completely
    return STYLE+top("Super Admin - Forgot Password","")+ """<div class='card'><h3>Reset Super Admin Password</h3><form method='POST'><label>Reset Key</label><input name='reset_key' required><label>New Password</label><input name='new_password' type='password' required><label>Confirm New Password</label><input name='confirm_password' type='password' required><button class='green'>Reset Password</button></form><a href='/'>Go Back To Login</a></div>"""+end()
@app.route("/import_template")
def import_template():
    if 'role' not in session:
        return redirect("/")
    out=io.StringIO()
    w=csv.writer(out)
    w.writerow(["item","qty","cost_price","selling_price","expiry_date"])
    return Response(out.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=stock_import_template.csv"})
@app.route("/import_stock",methods=["GET","POST"])
def import_stock():
    if 'role' not in session:
        return redirect("/")
    rows=[]
    if request.method=="POST":
        f=request.files.get("file")
        if f and f.filename:
            text=f.read().decode("utf-8-sig",errors="ignore")
            for r in csv.DictReader(io.StringIO(text)):
                r={(k or "").strip().lower():(v or "").strip() for k,v in r.items()}
                rows.append({
                    "item":r.get("item") or r.get("product") or r.get("name") or "",
                    "qty":r.get("qty") or r.get("quantity") or "",
                    "cost_price":r.get("cost_price") or r.get("cost") or "",
                    "selling_price":r.get("selling_price") or r.get("selling") or "",
                    "expiry_date":r.get("expiry_date") or r.get("expiry") or ""})
    trs=""
    for r in rows:
        trs+=f"""<tr>
        <td><input name="item" value="{r['item']}"></td>
        <td><input name="qty" type="number" step="any" value="{r['qty']}"></td>
        <td><input name="cost_price" type="number" step="any" value="{r['cost_price']}"></td>
        <td><input name="selling_price" type="number" step="any" value="{r['selling_price']}"></td>
        <td><input name="expiry_date" value="{r['expiry_date']}"></td></tr>"""
    table=f"""<form method="post" action="/import_stock_confirm">
    <table border="1"><tr><th>Item</th><th>Qty</th><th>Cost</th><th>Selling</th><th>Expiry (optional)</th></tr>{trs}</table>
    <button>Import</button></form>""" if rows else ""
    return f"""<h2>Import Stock</h2>
    <p><a href="/import_template">Download template</a></p>
    <form method="post" enctype="multipart/form-data">
    <input type="file" name="file" accept=".csv" required>
    <button>Preview</button></form>{table}
    <p><a href="/shop">Back</a></p>"""
@app.route("/import_stock_confirm",methods=["POST"])
def import_stock_confirm():
    if 'role' not in session:
        return redirect("/")
    items=request.form.getlist("item")
    qtys=request.form.getlist("qty")
    costs=request.form.getlist("cost_price")
    sells=request.form.getlist("selling_price")
    exps=request.form.getlist("expiry_date")
    bad=[]
    for i in range(len(items)):
        try:
            if not items[i].strip() or float(qtys[i])<=0 or float(costs[i])<0 or float(sells[i])<=0:
                bad.append(i+1)
        except:
            bad.append(i+1)
    if bad:
        return f"""<h3>Import blocked</h3>
        <p>Rows {bad} need item, qty, cost and selling price. Expiry is optional.</p>
        <button onclick="history.back()">Back to preview</button>"""
    conn=get_db()
    for i in range(len(items)):
        q=float(qtys[i]); c=float(costs[i]); s=float(sells[i])
        conn.execute("INSERT INTO purchases (shop_id,item,qty,price,cost_price,selling_price,expiry_date,total,created_by,created_by_role,date,branch_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (session.get("shop_id"),items[i].strip(),q,c,c,s,exps[i].strip(),q*c,session.get("name") or session.get("username"),session.get("role"),today_str(),cur_branch_id()))
    conn.commit(); conn.close()
    return redirect("/shop")

@app.route("/logout")
def logout(): session.clear(); return redirect("/")
    
@app.route("/reset_demo")
def reset_demo():
    if 'role' not in session:
        return redirect("/")
    conn = get_db()
    try:
        shop = conn.execute("SELECT * FROM shops WHERE id=?", (session.get('shop_id'),)).fetchone()
        if not shop or 'demo' not in shop['name'].lower():
            return "Only Demo Shop can be reset"
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        for t in tables:
            name = t[0]
            if name in ('shops', 'sqlite_sequence'):
                continue
            cols = [c[1] for c in conn.execute(f"PRAGMA table_info({name})").fetchall()]
            if 'shop_id' in cols:
                conn.execute(f"DELETE FROM {name} WHERE shop_id=?", (shop['id'],))
        conn.commit()
    except Exception as e:
        print("Reset error:", e)
    finally:
        try:
            conn.close()
        except:
            pass
    return redirect("/shop")    

@app.route("/change-password", methods=["GET","POST"])
def change_password():
    if 'role' not in session: return redirect("/")
    if request.method=="POST":
        old=request.form.get("old_password",""); new=request.form.get("new_password","")
        if len(new) < 6:
            return STYLE+top("Change Password","Too Short")+ "<div class='card'><p>New password must be at least 6 characters. <a href='/change-password'>Try again</a></p></div>"+end()
        conn=get_db()
        if session.get('role')=='superadmin' and check_pw(old, get_superadmin_password()):
            set_superadmin_password(new); return redirect("/superadmin")
        r=conn.execute("SELECT * FROM users WHERE username=? AND shop_id=?",(session.get('username'), session.get('shop_id'))).fetchone()
        if r and check_pw(old, safe(r,'password')):
            conn.execute("UPDATE users SET password=?, must_change=0, pwd_changed_at=? WHERE id=?",(store_pw(new),today_str(),r["id"])); conn.commit()
            return redirect("/shop")
        s=conn.execute("SELECT * FROM shops WHERE admin_user=? AND id=?",(session.get('username'), session.get('shop_id'))).fetchone()
        if s and check_pw(old, safe(s,'admin_pass')):
            conn.execute("UPDATE shops SET admin_pass=? WHERE id=?",(store_pw(new),s["id"])); conn.commit()
            try: conn.execute("UPDATE users SET password=?, must_change=0, pwd_changed_at=? WHERE username=? AND shop_id=?",(store_pw(new),today_str(),session.get('username'),session.get('shop_id'))); conn.commit()
            except: pass
            return redirect("/shop")
        return STYLE+top("Change Password","Wrong old password")+ "<div class='card'><p>Old password does not match. <a href='/change-password'>Try again</a></p></div>"+end()
    first=request.args.get("first")
    return STYLE+top("Change Password","All staff can change password. First login + every 90 days will prompt you.")+f"""<div class="card">{'<p><b>⚠️ Please change your password now — first login / 90 days have reached.</b></p>' if first else ''}<form method="post"><label>Old Password</label><input name="old_password" type="password" required><label>New Password</label><input name="new_password" type="password" required><button class="green">Change Password</button></form></div>"""+logout_bar()+end()

@app.route("/superadmin-reset-user", methods=["GET","POST"])
def superadmin_reset_user():
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db()
    if request.method=="POST":
        sid=int(request.form.get("shop_id") or 0); uname=request.form.get("username","").strip(); newpw=request.form.get("new_password","").strip()
        if len(newpw) < 6:
            return STYLE+top("Reset Failed","")+ "<div class='card'><p>Password must be at least 6 characters. <a href='/superadmin-reset-user'>Go Back</a></p></div>"+end()
        u=conn.execute("SELECT * FROM users WHERE username=? AND shop_id=?",(uname,sid)).fetchone()
        if u:
            conn.execute("UPDATE users SET password=?, must_change=1, pwd_changed_at=? WHERE id=?",(store_pw(newpw),today_str(),u["id"])); conn.commit()
        sh=conn.execute("SELECT * FROM shops WHERE id=? AND admin_user=?",(sid,uname)).fetchone()
        if sh:
            conn.execute("UPDATE shops SET admin_pass=? WHERE id=?",(store_pw(newpw),sid)); conn.commit()
        if not u and not sh:
            return STYLE+top("Reset Failed","")+ "<div class='card'><p>User not found in that shop. <a href='/superadmin-reset-user'>Try again</a></p></div>"+end()
        return STYLE+top("Reset Done","")+f"<div class='card'><h3>Password Reset</h3><p>User <b>{uname}</b> new temporary password is: <b>{newpw}</b><br>Give it to the person. They will be asked to change it on login.</p><a href='/superadmin'>Go Back</a></div>"+end()
    shops=conn.execute("SELECT * FROM shops ORDER BY name").fetchall()
    opts="".join([f"<option value='{s['id']}'>{s['name']}</option>" for s in shops])
    return STYLE+top("Reset Staff Password","Super Admin")+f"""<div class='card'><h3>Reset Any Staff / MD Password</h3><p>Use this when anyone forgets password. Type a new temporary password.</p><form method='POST'><label>Select Shop</label><select name='shop_id'>{opts}</select><label>Username</label><input name='username' required><label>New Temporary Password</label><input name='new_password' required><button class='green'>Reset Password</button></form></div><a href='/superadmin'>Go Back</a>"""+end()

@app.route("/superadmin")
def superadmin():
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db(); shops=conn.execute("SELECT * FROM shops ORDER BY id DESC").fetchall()
    traffic=[]
    for s in shops:
        sc=conn.execute("SELECT COUNT(*) as c FROM sales WHERE shop_id=?",(s["id"],)).fetchone()
        pc=conn.execute("SELECT COUNT(*) as c FROM purchases WHERE shop_id=?",(s["id"],)).fetchone()
        rc=conn.execute("SELECT COUNT(*) as c FROM requests WHERE shop_id=?",(s["id"],)).fetchone()
        uc=conn.execute("SELECT COUNT(*) as c FROM users WHERE shop_id=?",(s["id"],)).fetchone()
        try:
            cutoff=(datetime.date.today()-datetime.timedelta(days=30)).isoformat()
            sc30=conn.execute("SELECT COUNT(*) as c FROM sales WHERE shop_id=? AND date>=?",(s["id"],cutoff)).fetchone()
            pc30=conn.execute("SELECT COUNT(*) as c FROM purchases WHERE shop_id=? AND date>=?",(s["id"],cutoff)).fetchone()
            act30=int(safe(sc30,'c'))+int(safe(pc30,'c'))
        except: act30=0
        try:
            today_sales=conn.execute("SELECT COUNT(*) as c FROM sales WHERE shop_id=? AND date=?",(s["id"],today_str())).fetchone()
            today_n=int(safe(today_sales,'c'))
        except: today_n=0
        total=int(safe(sc,'c'))+int(safe(pc,'c'))+int(safe(rc,'c'))

        dl=None
        try:
            exp_str=str(safe(s,'sub_expiry') or '')
            if exp_str:
                exp=datetime.datetime.strptime(exp_str[:10], "%Y-%m-%d").date()
                dl=(exp - datetime.date.today()).days
        except:
            dl=None
        traffic.append({"shop":s,"sales":int(safe(sc,'c')),"purchases":int(safe(pc,'c')),"total":total, "days_left":dl, "staff":int(safe(uc,'c')), "act30":act30, "today_n":today_n})
    traffic_sorted=sorted(traffic, key=lambda x: x["total"], reverse=True)
    rows="".join([f"<tr><td>{t['shop']['name']}</td><td>{t['shop']['admin_user']}</td><td>{'🟢 ON' if t['shop']['is_active'] else '🔴 OFF'}</td><td>{t['sales']} sales / {t['purchases']} purch</td><td><b>{t['total']}</b></td><td>👥 {t['staff']} staff — <a href='/superadmin-shop-staff/{t['shop']['id']}'>View Staff</a></td><td>30d: {t['act30']} | Today: {t['today_n']} sales</td><td>{'No expiry' if t['days_left'] is None else str(t['days_left'])+' days left'}</td><td><a href='/edit-shop/{t['shop']['id']}'>Edit</a> | <a href='/toggle-shop/{t['shop']['id']}'>ON/OFF</a> | <a href='/delete-shop/{t['shop']['id']}' onclick=\"return confirm('Delete this shop?')\" style='color:#dc2626;font-weight:800'>Delete</a></td></tr>" for t in traffic_sorted])
    meter=""
    _max_t = max([t["total"] for t in traffic_sorted], default=0) or 1
    for t in traffic_sorted:
        col="red" if (t["days_left"] if t["days_left"] is not None else 999) < 7 else "green"
        dl_txt="No expiry" if t["days_left"] is None else (f"Expired {abs(t['days_left'])} day(s) ago" if t["days_left"]<0 else str(t["days_left"])+" days left")                                                                    
        _pct = int(t["total"]*100/_max_t) if _max_t else 0
        meter+='<div class="row-card"><div><b>'+str(t["shop"]["name"])+'</b> - ('+str(t["total"])+') activities (30 days: '+str(t["act30"])+', Today: '+str(t["today_n"])+' sales, Staff: '+str(t["staff"])+') - <span style="color:'+col+';font-weight:bold">'+dl_txt+'</span><div style="background:#e2e8f0;height:10px;border-radius:6px;margin-top:6px"><div style="width:'+str(_pct)+'%;background:#16a34a;height:10px;border-radius:6px"></div></div><small>'+str(_pct)+'% of busiest shop</small></div></div>'
    shop_opts="".join([f"<option value='{s['id']}'>{s['name']} (ID {s['id']})</option>" for s in shops])
    # FIX 8: Pending Withdrawals visible on Superadmin
    try:
        _pend = conn.execute("SELECT * FROM referral_withdrawals WHERE status='Pending' ORDER BY id DESC").fetchall()
        _pend_total = sum(float(safe(w,'amount') or 0) for w in _pend)
        if _pend:
            _pend_rows = "".join([f"<tr><td><b>{dict((s['id'], s['name']) for s in shops).get(w['shop_id'], 'Shop '+str(w['shop_id']))}</b></td><td><b>{fmt(safe(w,'amount'))}</b></td><td>{w.get('bank','')} - {w.get('account','')} ({w.get('name','')})</td><td>{w.get('date','')}</td><td><a href='/approve-withdrawal/{w['id']}'><button class='small green'>Approve ✅</button></a> <a href='/reject-withdrawal/{w['id']}' onclick=\"return confirm('Reject this withdrawal?')\"><button class='small red'>Reject ❌</button></a></td></tr>" for w in _pend])
            _pend_html = f"""<div class="card" style="border:2px solid #dc2626"><b>💸 Pending Withdrawal Requests ({len(_pend)}) — Total: {fmt(_pend_total)}</b><table><tr><th>Shop</th><th>Amount</th><th>Bank Details</th><th>Date</th><th>Action</th></tr>{_pend_rows}</table></div>"""
        else:
            _pend_html = """<div class="card" style="border:2px solid #16a34a"><b>💸 Pending Withdrawal Requests (0)</b><p class="muted">No pending withdrawals. All clear ✅</p></div>"""
    except Exception as _e:
        _pend_html = ""
    return STYLE+top("Super Admin","Super Admin")+(_pend_html if REFERRAL_ENABLED else "")+f"""<div class="card"><b>Create Shop</b><form method="post" action="/create-shop"><label>Shop Name</label><input name="name" required><label>MD/CEO Username</label><input name="admin_user" required><label>MD/CEO Password</label><input name="admin_pass" type="password" required><label>Subscription Plan</label><select name="plan"><option value="14">14 Days Trial - FREE</option><option value="30">30 Days</option><option value="90">90 Days</option><option value="365">Yearly (365 Days)</option></select><button>Create Shop</button></form></div><div class="card"><b>Add Staff</b><form method="post" action="/superadmin-create-user"><label>Select Shop</label><select name="shop_id">{shop_opts}</select><label>Full Name</label><input name="name" required><label>Username</label><input name="username" required><label>Password</label><input name="password" type="password" required><label>Role</label><select name="role"><option value="owner">MD/CEO</option><option value="manager">Manager</option><option value="sales">Salesperson</option><option value="operations">Operations (Sales + Manager)</option><option value="admin">Admin</option></select><button class="green">Create MD / Staff</button></form></div><div class="card"><b>Demo Shop for Marketers</b><br>Shop: DEMO SHOP - For Marketers Only<br>MD: demo_md / demo1234<br>Manager: demo_manager / demo1234<br>Sales: demo_sales / demo1234<br><a href='/'>Go to Login</a></div><div class="card"><b>📊 Traffic Meter</b><br>{meter or 'No traffic yet.'}</div><div class="card"><table><tr><th>Shop</th><th>MD User</th><th>Sub</th><th>Traffic</th><th>Total</th><th>Days Left</th><th>Action</th></tr>{rows}</table></div><div class="card"><a href="/edit-subscription-prices"><button class="blue">⚙️ Edit Subscription Prices</button></a></div><div class="card"><a href="/subscription-payments"><button class="green">💳 Subscription Payments - Confirm Renewal</button></a></div><div class="card"><a href="/superadmin-reset-user"><button class="blue">🔑 Reset Staff Password - For Forgotten Password</button></a></div><div class="card"><a href="/superadmin-forgot-password"><button class="blue">🔑 Reset Super Admin Password</button></a></div><div class="card"><a href="/superadmin-news"><button class="green">📰 Post / Manage News</button></a></div>"""+logout_bar()+end()
@app.route("/request-withdrawal", methods=["POST"])
def request_withdrawal():
    if session.get('role')!='owner': return blocked_msg("Only MD/CEO can request withdrawal.")
    conn=get_db(); sid=session.get('shop_id')
    try:
        earns=conn.execute("SELECT * FROM referral_earnings WHERE referrer_shop_id=?",(sid,)).fetchall()
        wds=conn.execute("SELECT * FROM referral_withdrawals WHERE shop_id=?",(sid,)).fetchall()
        total=sum(float(safe(e,'amount') or 0) for e in earns)
        used=sum(float(safe(w,'amount') or 0) for w in wds if str(safe(w,'status') or '') in ('Approved','Pending'))
        avail=total-used
        amt=_f(request.form.get("amount"))
        if avail<5000: return f"Available earnings {fmt(avail)} is below N5,000 minimum. <a href='/shop'>Go Back</a>"
        if amt<=0 or amt>avail: return f"Enter amount between 1 and {fmt(avail)}. <a href='/shop'>Go Back</a>"
        conn.execute("INSERT INTO referral_withdrawals (shop_id, amount, bank, account, name, status, date) VALUES (?,?,?,?,?,?,?)",(sid,amt,request.form.get("bank"),request.form.get("account"),request.form.get("name"),'Pending',today_str())); conn.commit()
    except Exception as e: return f"REAL ERROR: {e} <a href='/shop'>Go Back</a>"
    return redirect("/shop")

@app.route("/approve-withdrawal/<int:wid>")
def approve_withdrawal(wid):
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db(); conn.execute("UPDATE referral_withdrawals SET status='Approved' WHERE id=?",(wid,)); conn.commit(); return redirect("/superadmin")

@app.route("/reject-withdrawal/<int:wid>")
def reject_withdrawal(wid):
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db(); conn.execute("UPDATE referral_withdrawals SET status='Rejected' WHERE id=?",(wid,)); conn.commit(); return redirect("/superadmin")
@app.route("/superadmin-shop-staff/<int:sid>")
def superadmin_shop_staff(sid):
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db(); shop=conn.execute("SELECT * FROM shops WHERE id=?",(sid,)).fetchone()
    users=conn.execute("SELECT * FROM users WHERE shop_id=? ORDER BY id",(sid,)).fetchall()
    rows="".join([f"<tr><td>{u['name']}</td><td>{display_role(u['role'])}</td><td>{u['username']}</td><td>{u['id']}</td></tr>" for u in users]) or "<tr><td colspan='4'>No staff yet.</td></tr>"
    return STYLE+top(f"Staff - {shop['name'] if shop else sid}","Super Admin")+f"<div class='card'><b>Staff in this shop: {len(users)}</b><table><tr><th>Name</th><th>Role</th><th>Username</th><th>ID</th></tr>{rows}</table><br><a href='/superadmin'>Back to Super Admin</a></div>"+end()
@app.route("/create-shop", methods=["POST"])
def create_shop():
    if session.get('role')!='superadmin': return blocked_msg()
    try: days=int(request.form.get("plan","30"))
    except: days=30
    exp=(datetime.date.today()+datetime.timedelta(days=days)).isoformat()
    conn=get_db(); conn.execute("INSERT INTO shops (name, admin_user, admin_pass, sub_expiry) VALUES (?,?,?,?)", (request.form.get("name"), request.form.get("admin_user"), store_pw(request.form.get("admin_pass")), exp))
    conn.commit()
    try:
        sid=conn.execute("SELECT id FROM shops WHERE admin_user=? ORDER BY id DESC LIMIT 1",(request.form.get("admin_user"),)).fetchone()
        conn.execute("INSERT INTO users (shop_id, username, password, role, name, must_change, pwd_changed_at) VALUES (?,?,?,?,?,1,?)",(sid["id"],request.form.get("admin_user"),store_pw(request.form.get("admin_pass")),"owner",request.form.get("name"),today_str())); conn.commit()
    except: pass
    return redirect("/superadmin")

@app.route("/superadmin-create-user", methods=["POST"])
def superadmin_create_user():
    if session.get('role')!='superadmin': return blocked_msg()
    conn=get_db(); sid=int(request.form.get("shop_id") or 0); role=request.form.get("role"); u=request.form.get("username","").strip(); p=request.form.get("password","").strip(); nm=request.form.get("name")
    try:
        conn.execute("INSERT INTO users (shop_id, username, password, role, name, must_change, pwd_changed_at) VALUES (?,?,?,?,?,1,?)",(sid,u,store_pw(p),role,nm,today_str()))
        if role=='owner': conn.execute("UPDATE shops SET admin_user=?, admin_pass=? WHERE id=?",(u,store_pw(p),sid))
        conn.commit()
    except Exception as e: return f"REAL ERROR: {e} | sid={sid} u={u} role={role} nm={nm} <a href='/superadmin'>Go Back</a>"
    return redirect("/superadmin")

@app.route("/edit-shop/<int:sid>", methods=["GET","POST"])
def edit_shop(sid):
    if session.get('role')!='superadmin': return blocked_msg()
    conn=get_db()
    if request.method=="POST":
        try: maxb=max(1,int(request.form.get("max_branches") or 1))
        except: maxb=1
        conn.execute("UPDATE shops SET access_type=?, max_branches=? WHERE id=?",(request.form.get("access_type","dual"),maxb,sid)); conn.commit()

        new_pw=request.form.get("admin_pass","").strip()
        if new_pw:
            conn.execute("UPDATE shops SET name=?, admin_user=?, admin_pass=?, access_type=? WHERE id=?",(request.form.get("name"),request.form.get("admin_user"),store_pw(new_pw),request.form.get("access_type","operations"),sid))
            try: conn.execute("UPDATE users SET password=? WHERE username=? AND shop_id=?",(store_pw(new_pw),request.form.get("admin_user"),sid)); conn.commit()
            except: pass
        else:
            conn.execute("UPDATE shops SET name=?, admin_user=?, access_type=? WHERE id=?",(request.form.get("name"),request.form.get("admin_user"),request.form.get("access_type","operations"),sid))
        conn.commit(); return redirect("/superadmin")
    s=conn.execute("SELECT * FROM shops WHERE id=?",(sid,)).fetchone()
    return STYLE+top("Edit Shop","Super Admin")+f"""<div class="card"><form method="post"><label>Shop Name</label><input name="name" value="{s['name']}" required><label>MD Username</label><input name="admin_user" value="{s['admin_user']}" required><label>MD Password - Leave blank to keep old password, or type a NEW one</label><input name="admin_pass" type="password" placeholder="Leave blank to keep old"><label>Max Branches (1=Single, 2-3=Multi-Branch, 4+=Enterprise)</label><input name="max_branches" type="number" min="1" value="{safe(s,'max_branches') or 1}"><label>Account Type</label><select name="access_type"><option value="operations">Operations - MD/CEO + Operations</option><option value="premium">Premium - MD/CEO + Manager + Salesperson(s)</option><option value="multi-branch">Multi-Branch - Coming Next</option></select><button>Save</button></form></div><a href="/superadmin">Go Back</a>"""+end()

@app.route("/toggle-shop/<int:sid>")
def toggle_shop(sid):
    if session.get('role')!='superadmin': return blocked_msg()
    conn=get_db(); s=conn.execute("SELECT * FROM shops WHERE id=?",(sid,)).fetchone(); conn.execute("UPDATE shops SET is_active=? WHERE id=?",(0 if s["is_active"] else 1,sid)); conn.commit(); return redirect("/superadmin")

@app.route("/delete-shop/<int:sid>")
def delete_shop(sid):
    if session.get('role')!='superadmin': return blocked_msg()
    conn=get_db()
    for tbl in ["sales","purchases","debtors","creditors","losses","expenses","requests","submissions","alert_requests","users"]:
        try: conn.execute(f"DELETE FROM {tbl} WHERE shop_id=?",(sid,)); conn.commit()
        except: pass
    try: conn.execute("DELETE FROM shop_settings WHERE shop_id=?", (sid,)); conn.commit()
    except: pass
    try: conn.execute("DELETE FROM shops WHERE id=?",(sid,)); conn.commit()
    except: pass
    return redirect("/superadmin")

@app.route("/news")
def news_page():
    if 'role' not in session: return redirect("/")
    if session.get('role') not in ['owner','manager','admin']: return blocked_msg("Only MD/CEO & Manager can see Business News.")
    conn=get_db()
    # Add sponsored columns if not exist (safe to run every time)
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN is_sponsored INTEGER DEFAULT 0"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN sponsor_name TEXT DEFAULT ''"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN sponsor_phone_call TEXT DEFAULT ''"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN sponsor_phone_whatsapp TEXT DEFAULT ''"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN promo_code TEXT DEFAULT ''"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN price_text TEXT DEFAULT ''"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN ad_fee REAL DEFAULT 0"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN start_date TEXT DEFAULT ''"); conn.commit()
    except: pass
    try:
        conn.execute("ALTER TABLE business_news ADD COLUMN end_date TEXT DEFAULT ''"); conn.commit()
    except: pass
    conn.execute("CREATE TABLE IF NOT EXISTS sponsor_analytics (id INTEGER PRIMARY KEY, news_id INTEGER, shop_id INTEGER, event_type TEXT, date TEXT DEFAULT '')"); conn.commit()

    shop_rec=None
    try: shop_rec=conn.execute("SELECT * FROM shops WHERE id=?",(session.get('shop_id'),)).fetchone()
    except: pass
    shop_type = ""
    if shop_rec:
        try: shop_type = str(dict(shop_rec).get('business_type','') or dict(shop_rec).get('type','') or "")
        except: shop_type=""
    rows=conn.execute("SELECT * FROM business_news ORDER BY id DESC").fetchall()
    html=""
    for r in rows:
        d=dict(r)
        cat=d.get('category','General')
        if shop_type and cat not in ['General', shop_type, 'All']:
            continue
        # Track VIEW - only once per shop per day for this news
        if d.get('is_sponsored'):
            try:
                exists=conn.execute("SELECT id FROM sponsor_analytics WHERE news_id=? AND shop_id=? AND event_type='view' AND date=?",(d.get('id'), session.get('shop_id'), today_str())).fetchone()
                if not exists:
                    conn.execute("INSERT INTO sponsor_analytics (news_id, shop_id, event_type, date) VALUES (?,?,?,?)",(d.get('id'), session.get('shop_id'), 'view', today_str())); conn.commit()
            except: pass

        if d.get('is_sponsored'):
            html+=f"""<div class='card' style='border:2px solid #f59e0b;background:#fffbeb'>
            <span style='background:#f59e0b;color:white;padding:3px 8px;border-radius:10px;font-size:12px'><b>SPONSORED • Supplier Ad</b></span><br><br>
            <b>📰 {d.get('title','')}</b><br><span class='muted'>{cat} | {d.get('date','')}</span>
            <p>{d.get('body','')}</p>
            <p><b>Price: {d.get('price_text','')}</b></p>
            <p>Mention code <b>{d.get('promo_code','')}</b> to get <b>2% discount + FREE delivery if you are in CBD, Abuja.</b></p>
            <a href='/news/click/{d.get('id')}/call'><button class='orange'>Call: {d.get('sponsor_phone_call','')}</button></a>
            <a href='/news/click/{d.get('id')}/whatsapp'><button>WhatsApp: {d.get('sponsor_phone_whatsapp','')}</button></a>
            <br><small>Paid promotion by {d.get('sponsor_name','')}</small></div>"""
        else:
            html+=f"<div class='card'><b>📰 {d.get('title','')}</b><br><span class='muted'>{cat} | {d.get('date','')}</span><p>{d.get('body','')}</p></div>"
    if not html: html="<div class='card'><p>No business news yet. Check back tomorrow.</p></div>"
    return STYLE+top("Business News","News for your shop type")+f"<div class='wrap'>{html}<a href='/shop'><button>⬅️ Back to Dashboard</button></a></div>"+end()

@app.route("/news/click/<int:nid>/<kind>")
def news_click(nid, kind):
    if 'role' not in session: return redirect("/")
    conn=get_db()
    try:
        conn.execute("INSERT INTO sponsor_analytics (news_id, shop_id, event_type, date) VALUES (?,?,?,?)",(nid, session.get('shop_id'), 'call_click' if kind=='call' else 'whatsapp_click', today_str())); conn.commit()
        r=conn.execute("SELECT * FROM business_news WHERE id=?",(nid,)).fetchone()
        d=dict(r) if r else {}
        if kind=='call':
            return redirect(f"tel:{d.get('sponsor_phone_call','')}")
        else:
            phone="".join([c for c in str(d.get('sponsor_phone_whatsapp','')) if c.isdigit()])
            if phone.startswith("0"): phone="234"+phone[1:]
            msg=f"Hello, I saw {d.get('title','')} on Omeyi. Code: {d.get('promo_code','')}"
            return redirect(f"https://wa.me/{phone}?text={urllib.parse.quote(msg)}")
    except: pass
    return redirect("/news")

@app.route("/superadmin-sponsors")
def superadmin_sponsors():
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db()
    rows=conn.execute("SELECT * FROM business_news WHERE is_sponsored=1 ORDER BY id DESC").fetchall()
    html=""
    for r in rows:
        d=dict(r)
        nid=d.get('id')
        views=conn.execute("SELECT COUNT(*) as c FROM sponsor_analytics WHERE news_id=? AND event_type='view'",(nid,)).fetchone()
        calls=conn.execute("SELECT COUNT(*) as c FROM sponsor_analytics WHERE news_id=? AND event_type='call_click'",(nid,)).fetchone()
        was=conn.execute("SELECT COUNT(*) as c FROM sponsor_analytics WHERE news_id=? AND event_type='whatsapp_click'",(nid,)).fetchone()
        v=dict(views).get('c',0) if views else 0
        c=dict(calls).get('c',0) if calls else 0
        w=dict(was).get('c',0) if was else 0
        html+=f"<div class='card'><b>{d.get('sponsor_name','')} - {d.get('title','')}</b><br>Views: <b>{v}</b> | Call Clicks: <b>{c}</b> | WhatsApp Clicks: <b>{w}</b> | Total Leads: <b>{c+w}</b><br><span class='muted'>Ad Fee: ₦{d.get('ad_fee',0)} | {d.get('start_date','')} to {d.get('end_date','')}</span></div>"
    if not html: html="<div class='card'><p>No sponsored ads yet.</p></div>"
    return STYLE+top("Sponsor Report","Views + Clicks")+f"<div class='wrap'>{html}<a href='/superadmin'><button>Back</button></a></div>"+end()

@app.route("/delete-news/<int:nid>")
def delete_news(nid):
    conn=get_db()
    conn.execute("DELETE FROM business_news WHERE id=?",(nid,))
    conn.commit()
    return redirect("/superadmin-news")

@app.route("/superadmin-news", methods=["GET","POST"])
def superadmin_news():
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS business_news (id INTEGER PRIMARY KEY, category TEXT DEFAULT 'General', title TEXT DEFAULT '', body TEXT DEFAULT '', date TEXT DEFAULT '')"); conn.commit()
    if request.method=="POST":
        # In POST:
        conn.execute("INSERT INTO business_news (category, title, body, date, is_sponsored, sponsor_name, sponsor_phone_call, sponsor_phone_whatsapp, promo_code, price_text, ad_fee, start_date, end_date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
    (request.form.get('category','General'), request.form.get('title',''), request.form.get('body',''), today_str(),
    1 if request.form.get('is_sponsored')=='yes' else 0,
    request.form.get('sponsor_name',''), request.form.get('sponsor_phone_call',''), request.form.get('sponsor_phone_whatsapp',''),
    request.form.get('promo_code',''), request.form.get('price_text',''), float(request.form.get('ad_fee') or 0),
    request.form.get('start_date',''), request.form.get('end_date',''))); conn.commit(); return redirect("/superadmin-news")
    
    rows=conn.execute("SELECT * FROM business_news ORDER BY id DESC").fetchall()
    items="".join([f"<div class='card'><b>{dict(r).get('title','')}</b><br><span class='muted'>{dict(r).get('category','')} | {dict(r).get('date','')}</span><p>{dict(r).get('body','')}</p><a href='/delete-news/{dict(r).get('id')}'>Delete</a></div>" for r in rows])
    return STYLE+top("Manage News","Post news for shops")+f"""<div class='wrap'><div class='card'><form method='POST'>
    <label>Category</label><select name='category'><option>General</option><option>Pharmacy</option><option>Supermarket</option><option>Spare Parts</option><option>Beer Parlour</option><option>Garden</option><option>Boutique</option><option>Beauty Shop</option></select>
    <label>Title</label><input name='title' required>
    <label>News Body</label><textarea name='body' required></textarea>
    <label>Is this Sponsored? <select name='is_sponsored'><option value='no'>No - Normal News</option><option value='yes'>Yes - Sponsored Ad</option></select></label>
    <label>Sponsor Name</label><input name='sponsor_name' placeholder='e.g. Ezimma Medicals'>
    <label>Call Number</label><input name='sponsor_phone_call' placeholder='e.g. 0123401373'>
    <label>WhatsApp Number</label><input name='sponsor_phone_whatsapp' placeholder='e.g. 07072838883'>
    <label>Promo Code</label><input name='promo_code' placeholder='e.g. OMEYI-EZIMMA'>
    <label>Price Text</label><input name='price_text' placeholder='e.g. ₦5,000 per carton'>
    <label>Ad Fee (₦)</label><input name='ad_fee' type='number' value='5000'>
    <label>Start Date</label><input name='start_date' type='date' value='2026-12-03'>
    <label>End Date</label><input name='end_date' type='date' value='2026-12-09'>

    <button>Post News</button></form></div>{items}<a href='/superadmin'><button>Back</button></a></div>"""+end()



@app.route("/shop")
def shop():
    if session.get("role") == "superadmin":
        return redirect("/superadmin")
    if 'role' not in session: return redirect("/")
    conn=get_db(); sid=session.get('shop_id'); role=session.get('role'); me=session.get('username')
    vb=view_branch_id()
    def _bf(rows):
        return [r for r in rows if not vb or int(safe(r,'branch_id') or 0)==vb]

    period=request.args.get("period","all"); pstart=period_start(period)
    shop_rec=None
    alert_html=""
    banner=""
    days_left=None
    try: shop_rec=conn.execute("SELECT * FROM shops WHERE id=?",(sid,)).fetchone()
    except: pass
    try: banner=sub_banner(sid)
    except: banner=""
    if shop_rec:
        _sd=dict(shop_rec)
        demo_btn=""
        try:
            if _sd and 'demo' in str(_sd.get('name','')).lower():
                demo_btn="<div style='text-align:center;margin:10px 0'><a href='/reset_demo' onclick=\"return confirm('Reset ALL Demo Shop data? This cannot be undone.')\" style='background:#e11d48;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:bold'>Reset Demo</a></div>"
        except:
               pass
        banner=banner+demo_btn
    
        exp_str=str(safe(_sd,'sub_expiry') or '')
        if exp_str:
            try:
                _exp=datetime.datetime.strptime(exp_str[:10], "%Y-%m-%d").date()
                days_left=(_exp - datetime.date.today()).days
                if (datetime.date.today()- _exp).days > SUB_GRACE_DAYS:
                    return f"<h2 style='text-align:center;margin-top:100px'>Subscription Expired ⛔</h2><p style='text-align:center'>Shop {_sd.get('name')} subscription ended on {_exp}. Contact Superadmin to renew.</p><p style='text-align:center'><a href='/subscription'>Pay / Renew</a> | <a href='/logout'>Logout</a></p>"
                if 0 <= days_left <= 7:
                    alert_html = f"<div style='background:#ffcccc;border:2px solid red;padding:12px;text-align:center;font-weight:bold;color:#900;margin:10px 0'>🚨 Subscription go expire in {days_left} days — Expiry: {_exp}</div>"
            except:
                pass
    staff_list=_bf([dict(r) for r in conn.execute("SELECT * FROM users WHERE shop_id=? AND role!='owner' ORDER BY id",(sid,)).fetchall()]) if sid else []
    sales_all=_bf([dict(r) for r in conn.execute("SELECT * FROM sales WHERE shop_id=?",(sid,)).fetchall()])
    purch=_bf([dict(r) for r in conn.execute("SELECT * FROM purchases WHERE shop_id=?",(sid,)).fetchall()])
    dash_date = request.args.get("dash_date") or today_str()[:10]
    day_sales=[s for s in sales_all if str(safe(s,'date') or '')[:10]==dash_date]
    day_purch=[p for p in purch if str(safe(p,'date') or '')[:10]==dash_date]
    sales=[s for s in sales_all if str(safe(s,'date') or '')>=pstart] if period!='all' else sales_all
    sales_total=sum(float(safe(r,'total') or 0) for r in day_sales)
    purch_total=sum(float(safe(r,'total') or 0) for r in day_purch)
    cogs_total=sum(float(safe(r,'cost_price') or 0)*float(safe(r,'qty') or 0) for r in day_sales)
    gross_profit=sales_total-cogs_total
    all_losses=_bf([dict(r) for r in conn.execute("SELECT * FROM losses WHERE shop_id=?",(sid,)).fetchall()])
    all_exp=_bf([dict(r) for r in conn.execute("SELECT * FROM expenses WHERE shop_id=?",(sid,)).fetchall()])
    total_losses=sum(float(safe(r,'amount') or 0) for r in all_losses if str(safe(r,'date') or '')[:10]==dash_date)
    total_exp=sum(float(safe(r,'amount') or 0) for r in all_exp if str(safe(r,'date') or '')[:10]==dash_date)
    profit_loss=gross_profit-total_losses-total_exp
    debtors=_bf([dict(r) for r in conn.execute("SELECT * FROM debtors WHERE shop_id=? ORDER BY id DESC LIMIT 50",(sid,)).fetchall()])
    creditors=_bf([dict(r) for r in conn.execute("SELECT * FROM creditors WHERE shop_id=? ORDER BY id DESC LIMIT 50",(sid,)).fetchall()])
    expenses=_bf([dict(r) for r in conn.execute("SELECT * FROM expenses WHERE shop_id=? ORDER BY id DESC",(sid,)).fetchall()])
    losses=_bf([dict(r) for r in conn.execute("SELECT * FROM losses WHERE shop_id=? ORDER BY id DESC",(sid,)).fetchall()])
    requests_list=_bf([dict(r) for r in conn.execute("SELECT * FROM requests WHERE shop_id=? ORDER BY id DESC LIMIT 30",(sid,)).fetchall()])
    submissions=_bf([dict(r) for r in conn.execute("SELECT * FROM submissions WHERE shop_id=? ORDER BY id DESC LIMIT 50",(sid,)).fetchall()])
    alerts=_bf([dict(r) for r in conn.execute("SELECT * FROM alert_requests WHERE shop_id=? ORDER BY id DESC LIMIT 30",(sid,)).fetchall()])
    view_period=request.args.get("view_period","day")
    _base=parse_date(dash_date)
    if view_period=="week":
        _start=_base-timedelta(days=_base.weekday()); _end=_start+timedelta(days=6)
    elif view_period=="month":
        _start=_base.replace(day=1); _end=(_start+timedelta(days=32)).replace(day=1)-timedelta(days=1)
    elif view_period=="all":
        _start=datetime.date(2000,1,1); _end=datetime.date(2999,12,31)
    else:
        view_period="day"; _start=_end=_base
    def _in_range(rows):
        return [r for r in rows if str(_start) <= str(safe(r,'date') or '')[:10] <= str(_end)]
    purch_hist=_in_range(purch); expenses=_in_range(expenses); losses=_in_range(losses)

    items={}
    for r in purch:
        it=r["item"]; items.setdefault(it,{"item":it,"purch_qty":0,"sales_qty":0,"cost_price":safe(r,'cost_price'),"selling_price":safe(r,'selling_price'),"expiry_date":safe(r,'expiry_date'),"min_stock":safe(r,'min_stock'),"max_stock":safe(r,'max_stock')}); items[it]["purch_qty"]+=float(safe(r,'qty') or 0)
    for r in sales_all:
        it=r["item"]; items.setdefault(it,{"item":it,"purch_qty":0,"sales_qty":0,"cost_price":0,"selling_price":0,"expiry_date":"","min_stock":0,"max_stock":0}); items[it]["sales_qty"]+=float(safe(r,'qty') or 0)
    combined=[]
    for it,d in items.items():
        d["remaining"]=d["purch_qty"]-d["sales_qty"]; d["profit"]=(float(d["selling_price"] or 0)-float(d["cost_price"] or 0))*d["sales_qty"]
        d["status"]="⛔ Out" if d["remaining"]<=0 else ("⚠️ Low" if d["min_stock"] and d["remaining"]<=float(d["min_stock"]) else "✅ In Stock"); combined.append(d)
    stock_val_cost=sum(float(r["remaining"])*float(r["cost_price"] or 0) for r in combined)
    stock_val_sell=sum(float(r["remaining"])*float(r["selling_price"] or 0) for r in combined)
    opening_cost=purch_total; opening_sell=sum(float(safe(r,'qty') or 0)*float(safe(r,'selling_price') or 0) for r in purch)
    closing_cost=stock_val_cost; closing_sell=stock_val_sell
    try:
        open_qty_by_item={}
        for r in purch:
            if str(safe(r,'date') or '')[:10] < dash_date:
                open_qty_by_item[r["item"]]=open_qty_by_item.get(r["item"],0)+float(safe(r,'qty') or 0)
        for r in sales_all:
            if str(safe(r,'date') or '')[:10] < dash_date:
                open_qty_by_item[r["item"]]=open_qty_by_item.get(r["item"],0)-float(safe(r,'qty') or 0)
        price_by_item={d["item"]:(d["cost_price"],d["selling_price"]) for d in combined}
        opening_cost=sum(max(0,q)*float(price_by_item.get(it,(0,0))[0] or 0) for it,q in open_qty_by_item.items())
        opening_sell=sum(max(0,q)*float(price_by_item.get(it,(0,0))[1] or 0) for it,q in open_qty_by_item.items())
    except Exception:
        pass
    try:
        close_qty_by_item={}
        for r in purch:
            if str(safe(r,'date') or '')[:10] <= dash_date:
                close_qty_by_item[r["item"]]=close_qty_by_item.get(r["item"],0)+float(safe(r,'qty') or 0)
        for r in sales_all:
            if str(safe(r,'date') or '')[:10] <= dash_date:
                close_qty_by_item[r["item"]]=close_qty_by_item.get(r["item"],0)-float(safe(r,'qty') or 0)
                price_by_item={d["item"]:(d["cost_price"],d["selling_price"]) for d in combined}
                closing_cost=sum(max(0,q)*float(price_by_item.get(it,(0,0))[0] or 0) for it,q in close_qty_by_item.items())
                closing_sell=sum(max(0,q)*float(price_by_item.get(it,(0,0))[1] or 0) for it,q in close_qty_by_item.items())
    except Exception:
        pass

    perf={}
    for r in day_sales:
        it=r["item"]; perf.setdefault(it,{"item":it,"qty":0,"profit":0,"total":0})
        perf[it]["qty"]+=float(safe(r,'qty') or 0); perf[it]["profit"]+=(float(safe(r,'selling_price') or 0)-float(safe(r,'cost_price') or 0))*float(safe(r,'qty') or 0); perf[it]["total"]+=float(safe(r,'total') or 0)
    perf_list=list(perf.values()); most_selling=sorted(perf_list, key=lambda x: x["qty"], reverse=True)[:5]; most_profit=sorted(perf_list, key=lambda x: x["profit"], reverse=True)[:5]
    auto_alerts=[]
    for r in combined:
        if r["min_stock"] and r["remaining"]<=float(r["min_stock"]) and r["remaining"]>0: auto_alerts.append(f"⚠️ LOW STOCK: {r['item']} — {r['remaining']} remain (Min {r['min_stock']}) — Expedited Action Needed")
        if r["remaining"]<=0: auto_alerts.append(f"⛔ OUT OF STOCK: {r['item']} — 0 remain")
        if r["expiry_date"]:
            try:
                exp=datetime.date.fromisoformat(str(r["expiry_date"])[:10]); days=(exp-datetime.date.today()).days
                if 0<=days<=30: auto_alerts.append(f"⏰ EXPIRY ALERT: {r['item']} — Expires {r['expiry_date']} ({days} days left) — Expedited Action Needed")
                elif days<0: auto_alerts.append(f"🚨 EXPIRED: {r['item']} — Expired {r['expiry_date']}")
            except: pass
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS sent_alerts2 (k TEXT PRIMARY KEY)")
        for a in auto_alerts:
            k=today_str()[:10]+"|"+a
            if not conn.execute("SELECT k FROM sent_alerts2 WHERE k=?",(k,)).fetchone():
                conn.execute("INSERT INTO sent_alerts2 (k) VALUES (?)",(k,))
                notify_connect("Stock / Expiry Alert", a)
        conn.commit()
    except Exception as e: auto_alerts.append(f"ALERT SEND ERROR: {e}")    
    tl_opts="".join([f"<option>{t}</option>" for t in TIMELINES])
    dr_opts="".join([f"<option>{t}</option>" for t in DEBTOR_REASONS])
    lr_opts="".join([f"<option>{t}</option>" for t in LOSS_REASONS])
    if role=='sales':
        my_sales=[s for s in sales_all if s['created_by']==me]; my_debt=[d for d in debtors if d['created_by']==me]
        st=period_totals(my_sales); dt=period_totals(my_debt,'date')
        html=STYLE+top(f"Welcome, {session.get('name')} (Salesperson)",f"Shop ID {sid} • Today {today_str()}")
        html+=""
        html+=logout_bar()
        bdate = request.args.get("bdate") or today_str()[:10]
        my_sales_day = [s for s in my_sales if str(s.get("date",""))[:10] == bdate]
        my_debt_day = [d for d in my_debt if str(d.get("date",""))[:10] == bdate]
        day_sales_total = sum(float(safe(s,'total') or 0) for s in my_sales_day)
        day_debt_total = sum(float(safe(d,'amount') or 0) for d in my_debt_day)
        html += f"""<div class="section">📊 My Breakdown — Sales & Debtors</div><div class="card"><p>Choose a date to view Sales & Debtors</p><form method="get"><input type="date" name="bdate" value="{bdate}"> <button>View</button></form><p><b>Showing:</b> {bdate} | Total Sales: {fmt(day_sales_total)} | Total Debtors: {fmt(day_debt_total)}</p><table><tr><th>Item</th><th>Qty</th><th>Amount</th><th>Type</th><th>Date</th></tr>"""
        for s in my_sales_day:
            html += f"<tr><td>{s['item']}</td><td>{s['qty']}</td><td>{fmt(safe(s,'total'))}</td><td>Sale</td><td>{s['date']}</td></tr>"
        for d in my_debt_day:
            bal = float(safe(d,'amount') or 0) - float(safe(d,'paid_amount') or 0)
            html += f"<tr><td>{d.get('item','')} - {d['name']}</td><td>-</td><td>{fmt(bal)}</td><td>Debtor</td><td>{d['date']}</td></tr>"
        html += "</table></div>"
        html+=" <div class='section'>📦 Inventory / Stock List — With Cost + Selling Price</div><div class='card'><table><tr><th>Item</th><th>Qty In Stock</th><th>Cost Price</th><th>Selling Price</th><th>Status</th></tr>"
        for r in combined: html+=f"<tr><td><b>{r['item']}</b></td><td>{r['remaining']}</td><td>{fmt(r['cost_price'])}</td><td>{fmt(r['selling_price'])}</td><td>{r['status']}</td></tr>"
        html+="</table></div>"
        opts="".join([f"<option value='{r['item']}' data-price='{r['selling_price']}'>{r['item']} - Available {r['remaining']} - {fmt(r['selling_price'])}</option>" for r in combined if r['remaining']>0])
        html+=f"""<div class="section">🛒 My Sales — Add Sale</div><div class="card"><form method="post" action="/sell"><label>🔍 Search Product (type name)</label><input type="text" id="saleSearch" placeholder="Type product name..." oninput="filterSaleItems(this.value)"><label>Item</label><select name="item" id="saleItemSelect" onchange="autoSalePrice()">{opts}</select><div class="grid2"><div><label>Qty</label><input name="qty" type="number" step="any" required></div><div><label>Selling Price (₦) Per One — auto-filled, you can edit</label><input name="price" id="salePriceInput" type="number" step="any" required></div></div><label>Or new item</label><input name="item_new"><button class="green">ADD SALE</button></form><script>function filterSaleItems(q){{var s=document.getElementById('saleItemSelect');q=(q||'').toLowerCase();for(var i=0;i<s.options.length;i++){{var o=s.options[i];o.style.display=o.text.toLowerCase().includes(q)?'':'none';}}var first=null;for(var j=0;j<s.options.length;j++){{if(s.options[j].style.display!=='none'){{first=s.options[j];break;}}}}if(first){{s.value=first.value;autoSalePrice();}}}}function autoSalePrice(){{var s=document.getElementById('saleItemSelect');var p=document.getElementById('salePriceInput');if(s&&s.selectedOptions[0]){{p.value=s.selectedOptions[0].getAttribute('data-price')||'';}}}}autoSalePrice();</script></div>"""
        html+=f"<div class='section'>👥 My Debtors — See & Settle Full / Partial + Timeline</div><div class='card'><form method='post' action='/add_debtor'><label>Customer Name</label><input name='name' required><label>Amount (₦)</label><input name='amount' type='number' step='any' required><label>Phone</label><input name='phone'><label>Item</label><input name='item'><label>Reason For Debtor</label><select name='reason'>{dr_opts}</select><label>Settlement Timeline</label><select name='timeframe'>{tl_opts}</select><button>Add Debtor</button></form><hr>"
        for r in my_debt:
            bal=float(safe(r,'amount') or 0)-float(safe(r,'paid_amount') or 0)
            html+=f"<div class='row-card'><div><b>{r['name']}</b> - Total {fmt(r['amount'])} | Paid {fmt(safe(r,'paid_amount'))} | Balance {fmt(bal)} - {r['status']} - {r['item']} - Reason: {r['reason']} - Timeline: {r['timeframe']}</div><a href='/settle_debtor_form/{r['id']}'><button class='small green'>Settle Full / Partial</button></a></div>"
        html+="</div>"
        html+="<div class='section'>🧾 My Sales Records</div><div class='card'><table><tr><th>Item</th><th>Qty</th><th>Total</th><th>Date</th></tr>"
        for r in my_sales: html+=f"<tr><td>{r['item']}</td><td>{r['qty']}</td><td>{fmt(safe(r,'total'))}</td><td>{r['date']}</td></tr>"
        html+="</table></div>"
        return html+logout_bar()+end()
    html=STYLE+top(f"Welcome, {session.get('name')} ({display_role(session.get('actual_role') or role)})",f"Shop ID {sid} • Today {today_str()}")
    html+=banner+alert_html
    html+=logout_bar()
    if role=='owner' and shop_rec:
        html+=f"""<div class="card" style="border:2px solid #0b3d91"><div class="section" style="margin:0 0 10px">👑 MD/CEO</div><table><tr><th>Name</th><td><b>{shop_rec['name']}</b></td></tr><tr><th>Designation</th><td><b>MD/CEO</b></td></tr><tr><th>Shop Name</th><td>{shop_rec['name']}</td></tr><tr><th>Shop ID</th><td>{sid}</td></tr></table></div>"""
    if REFERRAL_ENABLED and role=='owner' and shop_rec:
        _my_code = safe(shop_rec, 'referral_code') or ''
        _my_link = f"{APP_URL}/signup?ref={_my_code}" if _my_code else ''
        html+=f"""<div class="card" style="border:2px solid #16a34a"><b>🎁 Your Referral Link</b><p class="muted">Share this — when a new shop signs up with it, you earn referral reward.</p><p><b>Code: {_my_code}</b><br><span style="word-break:break-all">{_my_link}</span></p><a href="{_my_link}" target="_blank"><button class="green">Share My Link</button></a> <button onclick="navigator.clipboard.writeText('{_my_link}');alert('Link copied!')">Copy Link</button></div>"""
        # FIX 3+4: Earnings table + Withdrawal at N5000
    try:
        _refs=conn.execute("SELECT * FROM referrals WHERE referrer_shop_id=? ORDER BY id DESC",(sid,)).fetchall()
        _earns=conn.execute("SELECT * FROM referral_earnings WHERE referrer_shop_id=? ORDER BY id DESC",(sid,)).fetchall()
        _wds=conn.execute("SELECT * FROM referral_withdrawals WHERE shop_id=? ORDER BY id DESC",(sid,)).fetchall()
        _total_earn=sum(float(safe(e,'amount') or 0) for e in _earns)
        _approved_wd=sum(float(safe(w,'amount') or 0) for w in _wds if str(safe(w,'status') or '')=='Approved')
        _pending_wd=sum(float(safe(w,'amount') or 0) for w in _wds if str(safe(w,'status') or '')=='Pending')
        _avail=_total_earn-_approved_wd-_pending_wd
        _earn_rows="".join([f"<tr><td>{e.get('referred_shop_id','')}</td><td>{e.get('stage','')}</td><td>{fmt(safe(e,'amount'))}</td><td>{e.get('status','')} - {e.get('date','')}</td></tr>" for e in _earns]) or "<tr><td colspan='4'>No earnings yet. Share your referral link.</td></tr>"
        _ref_rows="".join([f"<tr><td>{r.get('referred_shop_name','')}</td><td>{r.get('plan','')}</td><td>{r.get('status','')}</td><td>{r.get('date','')}</td></tr>" for r in _refs]) or "<tr><td colspan='4'>No referrals yet.</td></tr>"
        _wd_rows="".join([f"<tr><td>{fmt(safe(w,'amount'))}</td><td>{w.get('bank','')} - {w.get('account','')} ({w.get('name','')})</td><td>{w.get('status','')}</td><td>{w.get('date','')}</td></tr>" for w in _wds]) or "<tr><td colspan='4'>No withdrawals yet.</td></tr>"
        if _avail>=5000:
            _wd_form=f"""<form method="post" action="/request-withdrawal"><label>Amount (Available {fmt(_avail)})</label><input name="amount" type="number" step="any" max="{_avail}" required><label>Bank</label><input name="bank" required><label>Account Number</label><input name="account" required><label>Account Name</label><input name="name" required><button class="green">Request Withdrawal</button></form>"""
        else:
            _wd_form=f"<p class='muted'>Withdraw when available earnings reach N5,000. You have {fmt(_avail)} available.</p>"
        if REFERRAL_ENABLED:
            html+=f"""<div class="card" style="border:2px solid #f59e0b"><b>💰 My Earnings</b><p>Total Earned: <b>{fmt(_total_earn)}</b> | Approved Withdrawn: {fmt(_approved_wd)} | Pending: {fmt(_pending_wd)} | <b>Available: {fmt(_avail)}</b></p><b>Who You Referred</b><table><tr><th>Shop</th><th>Plan</th><th>Status</th><th>Date</th></tr>{_ref_rows}</table><br><b>Who Paid & How Much You Earned</b><table><tr><th>Referred Shop ID</th><th>Stage</th><th>Earned</th><th>Status / Date</th></tr>{_earn_rows}</table><br><b>Withdrawal Requests</b><table><tr><th>Amount</th><th>Bank Details</th><th>Status</th><th>Date</th></tr>{_wd_rows}</table><br>{_wd_form}</div>"""
    except Exception as _e:
        html+=f"<div class='card'>Earnings table could not load: {_e}</div>"

    if role=='owner':
        html+="<div class='section'>👥 Staff List</div><div class='card'><table><tr><th>Name</th><th>Designation</th><th>Username</th><th>Performance</th></tr>"
        for u in staff_list:
            sc=sum(1 for s in sales_all if s['created_by']==u['username']); pc=sum(1 for s in purch if s['created_by']==u['username']); rc=sum(1 for s in requests_list if s['created_by']==u['username'])
            html+=f"<tr><td><b>{u['name']}</b></td><td>{display_role(u['role'])}</td><td>{u['username']}</td><td>{sc} sales / {pc} purch / {rc} req</td></tr>"
        if is_premium_shop(sid):
            html+="</table><hr><b>➕ Add Staff For My Shop</b><form method='post' action='/add_user'><label>Full Name</label><input name='name' required><label>Username</label><input name='username' required><label>Password</label><input name='password' type='password' required><label>Role</label><select name='role'><option value='manager'>Manager</option><option value='sales'>Salesperson</option><option value='operations'>Operations (Sales + Manager)</option><option value='admin'>Admin</option></select><button class='green'>Add Staff</button></form></div>"
        elif is_operations_shop(sid) and len(staff_list)<1:
            html+="</table><hr><b>Add Operations User (Manager + Salesperson)</b><form method='post' action='/add_user'><label>Full Name</label><input name='name' required><label>Username</label><input name='username' required><label>Password</label><input name='password' type='password' required><input type='hidden' name='role' value='operations'><button class='green'>Add Operations User</button></form></div>"
        elif is_operations_shop(sid):
            html+="</table><hr><p><b>Operations Account:</b> MD/CEO + Operations user already set.</p></div>"
        else:
            html+="</table><hr><p><b>Multi-Branch Account:</b> Branch staff coming in the Multi-Branch build.</p></div>"

    if role in ['owner','manager','admin']:        
        # FIXED: Opening narration line removed
        html += f"""<div class="card"><b>📊 Dashboard Totals</b><p>Choose a date to view Totals & Stock Values</p><form method="get"><input type="date" name="dash_date" value="{dash_date}"> <button>View</button></form><p><b>Showing:</b> {dash_date}</p><table>"""
        if role=='owner':
            html += f"""<tr><th>Opening Stock Value (Cost)</th><td>{fmt(opening_cost)}</td></tr><tr><th>Opening Stock Value (Selling)</th><td>{fmt(opening_sell)}</td></tr><tr><th>Closing Stock Value (Cost)</th><td>{fmt(closing_cost)}</td></tr><tr><th>Closing Stock Value (Selling)</th><td>{fmt(closing_sell)}</td></tr>"""
        html += f"""<tr><th>Total Stock Value (Cost)</th><td>{fmt(stock_val_cost)}</td></tr><tr><th>Total Stock Value (Selling)</th><td>{fmt(stock_val_sell)}</td></tr><tr><th>Total Sales Value</th><td>{fmt(sales_total)}</td></tr><tr><th>Total Purchases Value</th><td>{fmt(purch_total)}</td></tr><tr><th>Gross Profit Value</th><td>{fmt(gross_profit)}</td></tr><tr><th>Total Profit / Loss Value (Gross - Losses - Expenses)</th><td><b>{fmt(profit_loss)}</b></td></tr></table><br><div class="grid2"><a href="/subscription"><button class="orange">💳 Subscription</button></a><a href="/shop-settings"><button class="blue">⚙️ WhatsApp Settings</button></a></div>{'<a href="/print-transactions"><button style="margin-top:10px">🖨️ Print Transactions</button></a>' if role in ['owner','manager','admin'] else ''}</div>"""
        if role=='owner': html+="<div class='card'><b>🏢 Branches & Branch Staff</b><p class='muted'>Create branches, add Manager, Salesperson or Operations per branch</p><a href='/branches'><button class='green'>Open Branches / Add Staff</button></a></div>"
        html += "<div class='card' style='border:2px solid #16a34a'><b>🔔 Alerts & Connect</b><p class='muted'>Staff phone, email and WhatsApp permission for alerts</p><a href='/alerts-contacts'><button class='green'>Open Alerts & Connect</button></a></div>"
        # NEWS FEED LINK
        html += "<div class='card' style='border:2px solid #f59e0b'><b>📰 Business News For Your Shop</b><p class='muted'>Breaking news for your type of business - prices, NAFDAC, suppliers</p><a href='/news'><button class='orange'>View Business News</button></a></div>"

    if role=='owner':
        
        # FIXED: Pie Chart 1 = QUANTITY (qty), not money
        total_perf=sum(x["qty"] for x in perf_list) or 1; colors=["#0b3d91","#0ea5e9","#16a34a","#f59e0b","#dc2626"]; segs=[]; start=0
        for i,x in enumerate(most_selling):
            pct=x["qty"]/total_perf*100; segs.append(f"{colors[i%len(colors)]} {start:.1f}% {start+pct:.1f}%"); start+=pct
        grad=f"conic-gradient({', '.join(segs)})" if segs else "conic-gradient(#e2e8f0 0% 100%)"
        legend="".join([f"<div><span style='display:inline-block;width:12px;height:12px;background:{colors[i%len(colors)]}'></span> {x['item']} — {x['qty']:g} pcs ({x['qty']/total_perf*100:.1f}%)</div>" for i,x in enumerate(most_selling)])
        html+=f"""<div class='section'>📊 Most Selling Product</div><div class='card' style='text-align:center'><div class='pie' style='background:{grad}'></div><br>{legend or 'No sales yet'}<p class='muted'>Quantity of products sold</p></div>"""
    if role=='owner':
        total_profit_perf = sum(float(x.get("profit",0) or 0) for x in most_profit) or 1
        colors2 = ["#16a34a","#0b3d91","#f59e0b","#dc2626","#0ea5e9"]
        segs2 = []; start2 = 0
        for i,x in enumerate(most_profit):
            pct = float(x.get("profit",0) or 0)/total_profit_perf*100
            segs2.append(f"{colors2[i%len(colors2)]} {start2:.1f}% {start2+pct:.1f}%"); start2 += pct
        grad2 = f"conic-gradient({', '.join(segs2)})" if segs2 else "conic-gradient(#e2e8f0 0% 100%)"
        legend2 = "".join([f"<div><span style='display:inline-block;width:12px;height:12px;background:{colors2[i%len(colors2)]}'></span> {x['item']} — {fmt(x['profit'])} ({float(x.get('profit',0) or 0)/total_profit_perf*100:.1f}%)</div>" for i,x in enumerate(most_profit)])
        html += f"""<div class='section'>📊 Most Profitable Product</div><div class='card' style='text-align:center'><div class='pie' style='background:{grad2}'></div><br>{legend2 or 'No sales yet'}<p class='muted'>Profits on units sold</p></div>"""
    html+="<div class='section'>📦 Stock / Inventory</div><div class='card'><table><tr><th>Item</th><th>Purchased</th><th>Sold</th><th>Remaining</th><th>Cost</th><th>Selling</th><th>Expiry</th><th>Status</th></tr>"
    for r in combined: html+=f"<tr><td><b>{r['item']}</b></td><td>{r['purch_qty']}</td><td>{r['sales_qty']}</td><td><b>{r['remaining']}</b></td><td>{fmt(r['cost_price'])}</td><td>{fmt(r['selling_price'])}</td><td>{r['expiry_date'] or '-'}</td><td>{r['status']}</td></tr>"
    html+="</table></div>"
    html+=f"<div class='section'>🧾 Purchase History</div><div class='card'><p><b>Showing:</b> {_start} to {_end}</p><p><a href='/shop?dash_date={dash_date}&view_period=day'><button class='small'>Daily</button></a> <a href='/shop?dash_date={dash_date}&view_period=week'><button class='small'>Weekly</button></a> <a href='/shop?dash_date={dash_date}&view_period=month'><button class='small'>Monthly</button></a> <a href='/shop?dash_date={dash_date}&view_period=all'><button class='small'>All Time</button></a></p><table><tr><th>Item</th><th>Qty</th><th>Cost</th><th>Total</th><th>Date</th><th>By</th></tr>"
    for r in sorted(purch_hist, key=lambda x: int(safe(x,'id') or 0), reverse=True):
        html+=f"<tr><td><b>{r['item']}</b></td><td>{r['qty']}</td><td>{fmt(safe(r,'cost_price'))}</td><td>{fmt(safe(r,'total'))}</td><td>{r['date']}</td><td>{r['created_by']}</td></tr>"
    html+="</table></div>"
    if role=='admin':
        opts="".join([f"<option value='{r['item']}' data-price='{r['selling_price']}'>{r['item']} - Available {r['remaining']} - {fmt(r['selling_price'])}</option>" for r in combined if r['remaining']>0])
        html+=f"""<div class="section">🛒 Add Sale - Admin Only</div><div class="card"><form method="post" action="/sell"><label>🔍 Search Product (type name)</label><input type="text" id="saleSearch2" placeholder="Type product name..." oninput="filterSaleItems2(this.value)"><label>Item</label><select name="item" id="saleItemSelect2" onchange="autoSalePrice2()">{opts}</select><div class="grid2"><div><label>Qty</label><input name="qty" type="number" step="any" required></div><div><label>Selling Price (₦) — auto-filled, you can edit</label><input name="price" id="salePriceInput2" type="number" step="any" required></div></div><label>Or new item</label><input name="item_new"><button class="green">ADD SALE</button></form><script>function filterSaleItems2(q){{var s=document.getElementById('saleItemSelect2');q=(q||'').toLowerCase();for(var i=0;i<s.options.length;i++){{var o=s.options[i];o.style.display=o.text.toLowerCase().includes(q)?'':'none';}}var first=null;for(var j=0;j<s.options.length;j++){{if(s.options[j].style.display!=='none'){{first=s.options[j];break;}}}}if(first){{s.value=first.value;autoSalePrice2();}}}}function autoSalePrice2(){{var s=document.getElementById('saleItemSelect2');var p=document.getElementById('salePriceInput2');if(s&&s.selectedOptions[0]){{p.value=s.selectedOptions[0].getAttribute('data-price')||'';}}}}autoSalePrice2();</script></div>"""
    if role in ['manager','admin']:
        html+="""<div class="section">➕ Add Purchases<div class="card"><form method="post" action="/add_purchase" enctype="multipart/form-data"><label>Item Name</label><input name="item" required><div class="grid3"><div><label>Qty</label><input name="qty" type="number" step="any" required></div><div><label>Cost Price</label><input name="cost_price" type="number" step="any" required></div><div><label>Selling Price</label><input name="selling_price" type="number" step="any" required></div></div><div class="grid3"><div><label>Expiry Date</label><input name="expiry_date" type="date"></div><div><label>Min Stock</label><input name="min_stock" type="number" step="any" value="0"></div><div><label>Max Stock</label><input name="max_stock" type="number" step="any" value="0"></div></div><label>Receipt (optional)</label><input type="file" name="receipt" accept="image/*,.pdf"><button class="orange">ADD PURCHASE</button></form></div>"""
        html+="<div class='section'>📥 Bulk Upload Stock / Purchases</div><div class='card'><p>Upload Excel (.xlsx) or CSV with columns: <b>Item, Qty, Cost Price, Selling Price, Expiry Date, Min Stock, Max Stock</b></p><p><a href='/bulk_purchase_template'>⬇️ Download Template (CSV)</a></p><form method='post' action='/bulk_purchase_preview' enctype='multipart/form-data'><label>Choose Excel or CSV File</label><input type='file' name='bulk_file' accept='.csv,.xlsx' required><button class='green'>Preview Upload</button></form></div>"
    if role in ['manager','admin','owner']:
        html+="<div class='section'>👥 Debtors </div><div class='card'>"
        if role=='admin': html+=f"""<form method="post" action="/add_debtor_admin"><label>Customer Name</label><input name="name" required><label>Amount (₦)</label><input name="amount" type="number" step="any" required><label>Phone</label><input name="phone"><label>Item</label><input name="item"><label>Reason</label><select name="reason">{dr_opts}</select><label>Timeline</label><select name="timeframe">{tl_opts}</select><button>Add Debtor (Admin)</button></form><hr>"""
        for r in debtors:
            bal=float(safe(r,'amount') or 0)-float(safe(r,'paid_amount') or 0)
            btn=f"<a href='/settle_debtor_form/{r['id']}'><button class='small green'>Settle Full / Partial</button></a>" if role=='admin' else "<span class='muted'>View Only</span>"
            html+=f"<div class='row-card'><div><b>{r['name']}</b> - Total {fmt(r['amount'])} | Paid {fmt(safe(r,'paid_amount'))} | Bal {fmt(bal)} - {r['status']} - Reason: {r['reason']} - Timeline: {r['timeframe']}</div>{btn}</div>"
        html+="</div>"
    if role in ['manager','admin','owner']:
        html+="<div class='section'>🏦 Creditors </div><div class='card'>"
        if role in ['manager','admin']: html+=f"""<form method="post" action="/add_creditor"><label>Creditor Name</label><input name="name" required><label>Amount (₦)</label><input name="amount" type="number" step="any" required><label>Phone</label><input name="phone"><label>Item / Reason</label><input name="item"><label>Settlement Timeline</label><select name="timeframe">{tl_opts}</select><button>Add Creditor</button></form><hr>"""
        for r in creditors:
            bal=float(safe(r,'amount') or 0)-float(safe(r,'paid_amount') or 0)
            btn=f"<a href='/settle_creditor_form/{r['id']}'><button class='small'>Settle Full / Partial</button></a>" if role in ['manager','admin'] else "<span class='muted'>View Only</span>"
            html+=f"<div class='row-card'><div><b>{r['name']}</b> - Total {fmt(r['amount'])} | Paid {fmt(safe(r,'paid_amount'))} | Bal {fmt(bal)} - {r['status']} - Timeline: {r['timeframe']}</div>{btn}</div>"
        html+="</div>"
    if role in ['manager','admin','owner']:
        html+="<div class='section'>💸 Losses & Expenses</div><div class='card'>"
        if role in ['manager','admin']: html+=f"<form method='post' action='/add_loss'><label>Loss Item</label><input name='item' required><label>Amount</label><input name='amount' type='number' step='any' required><label>Reason For Loss</label><select name='reason'>{lr_opts}</select><button style='background:#dc2626'>Add Loss (Manager/Admin)</button></form><hr>"
        if role=='admin': html+=" <form method='post' action='/add_expense'><label>Expense Item (Admin Direct)</label><input name='item' required><label>Amount</label><input name='amount' type='number' step='any' required><label>Note</label><input name='note'><button>Add Expense (Admin Only)</button></form><hr>"
        for r in expenses: html+=f"<div class='row-card'><div><b>Expense: {r['item']}</b> - {r['note']}</div><b>{fmt(r['amount'])}</b></div>"
        for r in losses: html+=f"<div class='row-card'><div><b>Loss: {r['item']}</b> - Reason: {r['reason']}</div><b>{fmt(r['amount'])}</b></div>"
        html+="</div>"
    if role in ['manager','admin','owner']:
        html+="<div class='section'>📩 Requests</div><div class='card'>"
        if role in ['manager','admin']: html+="<form method='post' action='/add_request'><label>Type</label><select name='type'><option>Expenditure</option><option>Budget Request</option><option>Salary Schedule</option><option>Expense Request</option></select><label>Title</label><input name='title' required><label>Items / Details</label><textarea name='items'></textarea><label>Amount (₦)</label><input name='amount' type='number' step='any'><label>Notes</label><textarea name='note' required></textarea><button>Send</button></form><hr>"
        for r in requests_list:
            md_form=""
            if role=='owner' and r['status']=='Pending': md_form=f"""<form method="post" action="/md_remark/{r['id']}" style="margin-top:8px"><label>MD Remark — Approve</label><textarea name="remark" required></textarea><button class="small green">Save Remark & Approve</button></form><form method="post" action="/md_reject/{r['id']}" style="margin-top:6px"><label>MD Remark — Reject</label><textarea name="remark" required></textarea><button class="small red">Reject With Remark</button></form>"""
            resubmit=""
            if role in ['manager','admin'] and r['status']=='Rejected': resubmit=f"""<form method="post" action="/resubmit_request/{r['id']}" style="margin-top:8px"><label>Act On MD Remark & Resubmit</label><textarea name="note" required></textarea><button class="small orange">🔁 Resubmit</button></form>"""
            html+=f"<div class='row-card'><div><b>{r['type']}: {r['title']}</b> - {r['status']}<br><span class='muted'>{r['items']} | {fmt(r['amount'])}</span><br><b>Note:</b> {r['note']}<br>{('<b>MD Remark:</b> '+r['owner_feedback']) if r['owner_feedback'] else ''}{md_form}{resubmit}</div></div>"
        html+="</div>"
        try:
            _qty={}; _prof={}
            for r in day_sales:
                it=str(safe(r,'item') or '')
                _qty[it]=_qty.get(it,0)+float(safe(r,'qty') or 0)
                _prof[it]=_prof.get(it,0)+(float(safe(r,'selling_price') or 0)-float(safe(r,'cost_price') or 0))*float(safe(r,'qty') or 0)
            if _qty:
                low_item=min(_qty, key=lambda k: _qty[k])
                auto_alerts.append(f"📉 LOWEST SELLING: {low_item} - only {_qty[low_item]} sold on {dash_date}. Check price / display / stock.")
            if _prof:
                low_prof_item=min(_prof, key=lambda k: _prof[k])
                auto_alerts.append(f"💸 LESS PROFITABLE: {low_prof_item} - profit only {fmt(_prof[low_prof_item])} on {dash_date}. Consider price review or stop restocking.")
        except: pass
        html+="<div class='section'>🚨 Alert: Expiry & Stock level</div><div class='card'>"
        if auto_alerts: html+="<div style='background:#fef3c7;padding:12px;border-radius:10px;margin-bottom:10px'><b>🔔 Auto Alerts:</b><br>"+"<br>".join(auto_alerts)+"</div>"
        if role in ['manager','admin']: html+="<form method='post' action='/add_alert'><label>Alert Item</label><input name='alert_item' required><label>Alert Type</label><select name='alert_type'><option>Low Stock</option><option>Expiry</option><option>Urgent</option><option>Other</option></select><label>Manager Recommendation + Notes</label><textarea name='manager_message' required></textarea><label><input type='checkbox' name='expedited' value='yes' style='width:auto'> ⚡ EXPEDITED / URGENT</label><br><br><button class='orange'>Send</button></form><hr>"
        html+="<table><tr><th>Item</th><th>Type</th><th>Recommendation</th><th>Status</th><th>MD Remark</th><th>Action</th></tr>"
        for r in alerts:
            act=""
            if role=='owner' and r['status']=='Pending': act=f"""<form method="post" action="/md_alert_remark/{r['id']}"><input name="remark" placeholder="MD Remark" required><button class="small">Save Remark</button></form>"""
            else: act=f"<span class='muted'>{r['status']}</span>"
            html+=f"<tr><td><b>{r['alert_item']}</b></td><td>{r['alert_type']}</td><td>{r['manager_message']}</td><td>{r['status']}</td><td>{r['owner_remark'] or '-'}</td><td>{act}</td></tr>"
        html+="</table></div>"
    if role in ['manager','admin','owner']:
        html+="<div class='section'>📋 Reports</div><div class='card'>"
        if role in ["manager","admin"]:
            html+=f"""
    <div style='padding:14px;border-top:2px solid #111'>
    <form method='post' action='/submit_history'>
    <label>From Date (Calendar)</label><input type='date' name='from_date' value='{today_str()}' required>
    <label>To Date (Calendar)</label><input type='date' name='to_date' value='{today_str()}' required>
    <label>Sales Total (₦)</label><input name='sales_total' type='number' step='any' value=''>
    <label>Purchases Total (₦)</label><input name='purch_total' type='number' step='any' value=''>
    <label>Expenditures Total (₦)</label><input name='0' type='number' step='any' value=''>
    <label>Opening Stock (₦)</label><input name='opening_stock' type='number' step='any' value=''>
    <label>Closing Stock (₦)</label><input name='closing_stock' type='number' step='any' value=''>
    <label>Total Cost Prices (₦)</label><input name='cost_total' type='number' step='any' value=''>
    <label>Total Selling Prices (₦)</label><input name='selling_total' type='number' step='any' value=''>
    <label>Debtors - Who Owe Us (₦)</label><input name='debtors_total' type='number' step='any' value=''>
    <label>Creditors - Who We Owe (₦)</label><input name='creditors_total' type='number' step='any' value=''>
    <label>Loss Total (₦)</label><input name='losses_total' type='number' step='any' value=''>
    <label>Profit For Period (₦)</label><input name='profit_total' type='number' step='any' value=''>
    <label>Itemised Details - Break down the figures above (one per line)</label>
    <textarea name='details' rows='8' placeholder='e.g. Sales: Rice 50kg - 10 bags - N500,000'></textarea>
    <label><input type='checkbox' id='reviewCheck' style='width:auto;margin-right:8px' onchange="document.getElementById('submitBtn').disabled=!this.checked"> ✅ I have reviewed this report - I confirm it is correct</label>
    <button id='submitBtn' class='blue' disabled>Submit report</button>
    </form></div>
    """
        for s in submissions:
            md_form=""
            if role=='owner' and s['status']=='Submitted': md_form=f"""<form method="post" action="/md_submission_remark/{s['id']}" style="margin-top:8px"><label>MD Remark — Approve / Validate</label><textarea name="remark" required></textarea><button class="small green">Save MD Remark & Approve</button></form>"""
            html+=f"<div class='row-card'><div><b>{s['period']} — {s['period_label']} - {s['status']}</b><br><span class='muted'>{s['summary']} • {s['date']}</span><br><b>Manager Remark:</b> {s['manager_remark']}<br>{('<b>MD Remark:</b> '+s['owner_remark']) if s['owner_remark'] else ''}{md_form}</div></div>"
        html+="</div>"
    return html+logout_bar()+ "<div class='card' style='display:flex;gap:10px'><a href='/correct' style='flex:1'><button class='orange' style='width:100%'>✏️ Request Correction / Edit Entry</button></a><a href='/edit-history' style='flex:1'><button class='blue' style='width:100%'>📝 Edit History</button></a></div>" +end()
@app.route("/branches")
def branches_page():
    if session.get('role')!='owner': return blocked_msg("Only MD/CEO can manage branches.")
    conn=get_db(); sid=session.get('shop_id')
    shop=conn.execute("SELECT * FROM shops WHERE id=?",(sid,)).fetchone()
    maxb=int(safe(shop,'max_branches') or 1)
    rows=conn.execute("SELECT * FROM branches WHERE shop_id=? ORDER BY is_main DESC, id",(sid,)).fetchall()
    plan="Enterprise" if maxb>=4 else ("Multi-Branch" if maxb>=2 else "Single Branch")
    html=STYLE+top("🏢 Branches",f"{plan} • {len(rows)} of {maxb} branches used")
    html+="<div class='card'><a href='/shop'><button class='blue'>⬅️ Back to Dashboard</button></a></div>"
    for b in rows:
        bt=str(safe(b,'branch_type') or 'premium').lower()
        staff=conn.execute("SELECT * FROM users WHERE shop_id=? AND branch_id=? ORDER BY role,name",(sid,b['id'])).fetchall()
        html+=f"<div class='card'><b>{b['name']}</b> {'⭐ Main' if safe(b,'is_main') else ''}<br>Type: {bt}<br>Status: {safe(b,'status') or 'Active'}<hr><b>Staff:</b><br>"
        for st in staff: html+=f"• {st['name']} ({display_role(st['role'])}) - {st['username']}<br>"
        if not staff: html+="No staff yet.<br>"
        opts="<option value='manager'>Manager</option><option value='sales'>Salesperson</option>" if bt=='premium' else "<option value='operations'>Operations</option>"
        html+=f"<form method='post' action='/add-branch-user'><input type='hidden' name='branch_id' value='{b['id']}'><label>Full Name</label><input name='name' required><label>Username</label><input name='username' required><label>Password</label><input name='password' required><label>Role</label><select name='role'>{opts}</select><button class='green'>ADD STAFF TO THIS BRANCH</button></form></div>"

    if len(rows)<maxb:
        html+="""<div class='card'><h3>➕ Create Branch</h3><form method='post' action='/add-branch'><label>Branch Name</label><input name='name' required placeholder='e.g. Wuse Branch'><label>Branch Type</label><select name='branch_type'><option value='premium'>Premium - Manager + Salespeople</option><option value='operations'>Operations - MD + Operations</option></select><label>Address</label><input name='address'><label>Phone</label><input name='phone'><button class='green'>CREATE BRANCH</button></form></div>"""
    else:
        html+=f"<div class='card'>⛔ Branch limit reached ({maxb}). Contact Super Admin to increase max branches.</div>"
    return html+logout_bar()+end()

@app.route("/add-branch-user", methods=["POST"])
def add_branch_user():
    if session.get('role')!='owner': return blocked_msg("Only MD/CEO can add branch staff.")
    conn=get_db(); sid=session.get('shop_id')
    bid=int(request.form.get("branch_id") or 0); role=request.form.get("role")
    b=conn.execute("SELECT * FROM branches WHERE id=? AND shop_id=?",(bid,sid)).fetchone()
    if not b: return blocked_msg("Branch not found.")
    bt=str(safe(b,'branch_type') or 'premium').lower()
    if bt=='premium' and role not in ['manager','sales']: return blocked_msg("Premium branch: Manager or Salesperson only.")
    if bt=='operations' and role!='operations': return blocked_msg("Operations branch: Operations user only.")
    u=(request.form.get("username") or "").strip(); p=(request.form.get("password") or "").strip(); nm=request.form.get("name")
    if not u or not p: return blocked_msg("Fill username and password.")
    try:
        conn.execute("INSERT INTO users (shop_id,branch_id,username,password,role,name,must_change,pwd_changed_at) VALUES (?,?,?,?,?,?,1,?)",(sid,bid,u,store_pw(p),role,nm,today_str())); conn.commit()
    except Exception as e: return blocked_msg(f"Could not add user: {e}")
    return redirect("/branches")


@app.route("/add-branch", methods=["POST"])
def add_branch():
    if session.get('role')!='owner': return blocked_msg("Only MD/CEO can create branches.")
    conn=get_db(); sid=session.get('shop_id')
    shop=conn.execute("SELECT * FROM shops WHERE id=?",(sid,)).fetchone()
    maxb=int(safe(shop,'max_branches') or 1)
    cnt=conn.execute("SELECT COUNT(*) as c FROM branches WHERE shop_id=?",(sid,)).fetchone()
    if int(safe(cnt,'c'))>=maxb: return blocked_msg("Branch limit reached. Contact Super Admin.")
    name=(request.form.get("name") or "").strip()
    if not name: return blocked_msg("Enter branch name.")
    conn.execute("INSERT INTO branches (shop_id,name,address,phone,is_main,status,date,branch_type) VALUES (?,?,?,?,0,'Active',?,?)",(sid,name,request.form.get("address",""),request.form.get("phone",""),today_str(),request.form.get("branch_type","premium")))
    conn.commit(); return redirect("/branches")
@app.route("/add_user", methods=["POST"])
def add_user():
    if session.get('role') not in ['owner','superadmin']: return blocked_msg("Only MD/CEO or Super Admin can create staff.")
    conn=get_db(); sid=session.get('shop_id') if session.get('role')=='owner' else int(request.form.get("shop_id") or 0)
    role=request.form.get("role"); u=(request.form.get("username") or "").strip(); p=(request.form.get("password") or "").strip(); nm=request.form.get("name")
    if session.get('role')=='owner' and is_operations_shop(sid):
        existing=conn.execute("SELECT COUNT(*) c FROM users WHERE shop_id=? AND role!='owner'",(sid,)).fetchone()
        if role!='operations' or (existing and existing['c']>=1): return blocked_msg("Operations Account: MD/CEO + one Operations user only.")
    if session.get('role')=='owner' and not is_premium_shop(sid) and not is_operations_shop(sid): return blocked_msg("Adding staff is not available on this account type yet.")
    if role=='owner' and session.get('role')!='superadmin': return blocked_msg("Only Super Admin can create another MD/CEO.")
    if not sid or not u or not p: return "Fill shop, username & password <a href='/shop'>Go Back</a>"
    try:
        conn.execute("INSERT INTO users (shop_id, username, password, role, name, must_change, pwd_changed_at) VALUES (?,?,?,?,?,1,?)",(sid,u,store_pw(p),role,nm,today_str())); conn.commit()
    except Exception as e: return f"REAL ERROR: {e} <a href='/shop'>Go Back</a>"
    return redirect("/shop")

def _f(v, default=0):
    try: return float(v or 0)
    except: return default

@app.route("/sell", methods=["POST"])
def sell():
    if session.get('role') not in ['sales','admin']: return blocked_msg("MD & Manager cannot add sale.")
    item=(request.form.get("item_new") or request.form.get("item") or "").strip()
    qty=_f(request.form.get("qty")); price=_f(request.form.get("price"))
    if not item or qty<=0 or price<=0: return "Fill item, qty & price correctly <a href='/shop'>Go Back</a>"
    remain=stock_remaining(session.get('shop_id'), item)
    
    if qty>remain: return STYLE+top("Not Enough Stock","")+f"<div class='card'><h3>⛔ NOT ENOUGH</h3><p>Only {remain} remain.</p><a href='/shop'>Go Back</a></div>"+end()
    conn=get_db(); total=qty*price
    cp=0
    try:
        pr=conn.execute("SELECT cost_price FROM purchases WHERE shop_id=? AND item=? ORDER BY id DESC LIMIT 1",(session.get('shop_id'),item)).fetchone()
        if pr: cp=float(safe(pr,'cost_price') or 0)
    except: pass
    conn.execute("INSERT INTO sales (shop_id, branch_id, item, qty, price, cost_price, selling_price, total, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),item,qty,price,cp,price,total,session.get('username'),session.get('role'),today_str())); conn.commit()
    last=conn.execute("SELECT id FROM sales WHERE shop_id=? ORDER BY id DESC LIMIT 1",(session.get('shop_id'),)).fetchone(); nid=last["id"] if last else 0
    notify_connect("New Sale", f"{item} x{qty} = {fmt(total)}")
    return STYLE+top("Sale Added V2","")+f"<div class='card'><h3>✅ Sale Added: {item} x{qty} = {fmt(total)}</h3><a href='/sale-whatsapp/{nid}'><button class='green'>📲 Notify MD & Manager (Sale)</button></a><br><br><a href='/shop'>Go Back</a></div>"+end()

@app.route("/add_purchase", methods=["POST"])
def add_purchase():
    if session.get('role') not in ['manager','admin']: return blocked_msg("MD cannot add purchase.")
    conn=get_db(); qty=_f(request.form.get("qty")); cp=_f(request.form.get("cost_price")); sp=_f(request.form.get("selling_price"))
    if not request.form.get("item") or qty<=0: return "Fill item & qty <a href='/shop'>Go Back</a>"
    conn.execute("INSERT INTO purchases (shop_id, branch_id, item, qty, price, cost_price, selling_price, total, expiry_date, min_stock, max_stock, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),request.form.get("item"),qty,cp,cp,sp,qty*cp,request.form.get("expiry_date",""),_f(request.form.get("min_stock")),_f(request.form.get("max_stock")),session.get('username'),session.get('role'),today_str())); conn.commit()
    last=conn.execute("SELECT id FROM purchases WHERE shop_id=? ORDER BY id DESC LIMIT 1",(session.get('shop_id'),)).fetchone(); nid=last["id"] if last else 0
    rf=request.files.get("receipt"); conn.execute("UPDATE purchases SET receipt_name=?,receipt_type=?,receipt_data=? WHERE id=(SELECT MAX(id) FROM purchases)",(rf.filename,rf.mimetype,base64.b64encode(rf.read()).decode())) if rf and rf.filename else None; conn.commit()
    notify_connect("New Purchase", f"{request.form.get('item')} x{qty} = {fmt(qty*cp)}")
    return STYLE+top("Purchase Added","")+f"<div class='card'><h3>✅ Purchase Added</h3><a href='/purchase-whatsapp/{nid}'><button class='green'>📲 Notify MD & Manager (Purchase)</button></a><br><br><a href='/shop'>Go Back</a></div>"+end()

@app.route("/bulk_purchase_template")
def bulk_purchase_template():
    data="Item,Qty,Cost Price,Selling Price,Expiry Date,Min Stock,Max Stock\nExample Soap,24,500,700,2027-12-31,5,100\n"
    return Response(data,mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=stock_upload_template.csv"})

def _bulk_rows_from_file(f):
    name=(f.filename or "").lower(); raw=f.read(); rows=[]
    if name.endswith(".xlsx"):
        try:
            from openpyxl import load_workbook
        except:
            return None,"Excel reader not available on server. Please save as CSV and upload again."
        wb=load_workbook(io.BytesIO(raw),data_only=True); ws=wb.active
        vals=list(ws.iter_rows(values_only=True))
        if not vals: return [],""
        head=[str(c or "").strip().lower() for c in vals[0]]
        for r in vals[1:]: rows.append(dict(zip(head,r)))
        return rows,""
    text=raw.decode("utf-8-sig",errors="ignore")
    for r in csv.DictReader(io.StringIO(text)):
        rows.append({str(k or "").strip().lower():v for k,v in r.items()})
    return rows,""

def _bulk_pick(r,*names):
    for n in names:
        if r.get(n) not in (None,""): return r.get(n)
    return ""

@app.route("/bulk_purchase_preview",methods=["POST"])
def bulk_purchase_preview():
    if session.get('role') not in ['manager','admin']: return blocked_msg("MD cannot add purchase.")
    f=request.files.get("bulk_file")
    if not f or not f.filename: return "Choose a file <a href='/shop'>Go Back</a>"
    rows,err=_bulk_rows_from_file(f)
    if err: return err+" <a href='/shop'>Go Back</a>"
    conn=get_db()
    existing=[dict(r) for r in conn.execute("SELECT item,qty,cost_price FROM purchases WHERE shop_id=? AND date LIKE ?",(session.get('shop_id'),today_str()[:10]+"%")).fetchall()]
    html=STYLE+top("Preview Bulk Upload","Check before saving, nothing is saved yet")
    html+="<div class='card'><form method='post' action='/bulk_purchase_confirm'><table><tr><th>Include</th><th>Item</th><th>Qty</th><th>Cost</th><th>Selling</th><th>Expiry</th><th>Min</th><th>Max</th><th>Status</th></tr>"
    n=0
    for r in rows:
        item=str(_bulk_pick(r,"item","item name","product","product name") or "").strip()
        qty=_f(_bulk_pick(r,"qty","quantity")); cp=_f(_bulk_pick(r,"cost price","cost","cost_price")); sp=_f(_bulk_pick(r,"selling price","selling","selling_price","price"))
        expiry=str(_bulk_pick(r,"expiry date","expiry","expiry_date") or "")[:10]
        mn=_f(_bulk_pick(r,"min stock","min_stock","min")); mx=_f(_bulk_pick(r,"max stock","max_stock","max"))
        if not item or qty<=0: continue
        dup=any(str(e["item"]).strip().lower()==item.lower() and _f(e["qty"])==qty and _f(e["cost_price"])==cp for e in existing)
        status="Duplicate today" if dup else "New"; chk="" if dup else "checked"
        html+=f"<tr><td><input type='checkbox' name='include' value='{n}' {chk}></td><td>{item}</td><td>{qty}</td><td>{fmt(cp)}</td><td>{fmt(sp)}</td><td>{expiry}</td><td>{mn}</td><td>{mx}</td><td>{status}</td></tr>"        
        html+=f"<input type='hidden' name='item' value=\"{item}\"><input type='hidden' name='qty' value='{qty}'><input type='hidden' name='cost_price' value='{cp}'><input type='hidden' name='selling_price' value='{sp}'><input type='hidden' name='expiry_date' value='{expiry}'><input type='hidden' name='min_stock' value='{mn}'><input type='hidden' name='max_stock' value='{mx}'>"
        n+=1
    if n==0: return "No valid rows found. Check Item and Qty columns. <a href='/shop'>Go Back</a>"
    html+=f"</table><p><b>{n} items ready.</b> Untick any you do not want.</p><button class='green'>✅ Confirm and Add to Stock</button></form><br><a href='/shop'>Cancel</a></div>"
    return html+end()

@app.route("/bulk_purchase_confirm",methods=["POST"])
def bulk_purchase_confirm():
    if session.get('role') not in ['manager','admin']: return blocked_msg("MD cannot add purchase.")
    conn=get_db(); inc=[int(x) for x in request.form.getlist("include")]
    items=request.form.getlist("item"); qtys=request.form.getlist("qty"); cps=request.form.getlist("cost_price"); sps=request.form.getlist("selling_price")
    exps=request.form.getlist("expiry_date"); mns=request.form.getlist("min_stock"); mxs=request.form.getlist("max_stock")
    added=0
    for i in inc:
        qty=_f(qtys[i]); cp=_f(cps[i]); sp=_f(sps[i])
        if not items[i] or qty<=0: continue
        conn.execute("INSERT INTO purchases (shop_id, branch_id, item, qty, price, cost_price, selling_price, total, expiry_date, min_stock, max_stock, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),items[i],qty,cp,cp,sp,qty*cp,exps[i],_f(mns[i]),_f(mxs[i]),session.get('username'),session.get('role'),today_str()))
        added+=1
    conn.commit()
    return STYLE+top("Bulk Upload Done","")+f"<div class='card'><h3>✅ {added} items added to stock</h3><a href='/shop'>Go Back to Dashboard</a></div>"+end()

@app.route("/add_debtor", methods=["POST"])
def add_debtor():
    if session.get('role')!='sales': return blocked_msg("Only Salesperson can add debtor.")
    conn=get_db(); conn.execute("INSERT INTO debtors (shop_id, branch_id, name, amount, phone, item, reason, status, timeframe, paid_amount, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),request.form.get("name"),_f(request.form.get("amount")),request.form.get("phone",""),request.form.get("item",""),request.form.get("reason",""),"Owing",request.form.get("timeframe",""),0,session.get('username'),session.get('role'),today_str())); conn.commit()
    last=conn.execute("SELECT id FROM debtors WHERE shop_id=? ORDER BY id DESC LIMIT 1",(session.get('shop_id'),)).fetchone(); nid=last["id"] if last else 0
    notify_connect("New Debtor", f"{request.form.get('name')} owes {fmt(_f(request.form.get('amount')))} for {request.form.get('item','')}")
    return STYLE+top("Debtor Added","")+f"<div class='card'><h3>✅ Debtor Added</h3><a href='/debtor-whatsapp/{nid}'><button class='green'>📲 Notify MD & Manager (Debtor)</button></a><br><br><a href='/shop'>Go Back</a></div>"+end()

@app.route("/receipt/<int:pid>")
def receipt(pid):
    conn=get_db(); r=conn.execute("SELECT receipt_name,receipt_type,receipt_data FROM purchases WHERE id=? AND shop_id=?",(pid,session.get("shop_id"))).fetchone()
    return Response(base64.b64decode(r["receipt_data"]),mimetype=r["receipt_type"]) if r and r["receipt_data"] else "No receipt"

@app.route("/add_debtor_admin", methods=["POST"])
def add_debtor_admin():
    if session.get('role')!='admin': return blocked_msg("Only Admin.")
    conn=get_db(); conn.execute("INSERT INTO debtors (shop_id, branch_id, name, amount, phone, item, reason, status, timeframe, paid_amount, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),request.form.get("name"),_f(request.form.get("amount")),request.form.get("phone",""),request.form.get("item",""),request.form.get("reason",""),"Owing",request.form.get("timeframe",""),0,session.get('username'),session.get('role'),today_str())); conn.commit(); return redirect("/shop")

@app.route("/settle_debtor_form/<int:did>", methods=["GET","POST"])
def settle_debtor_form(did):
    if session.get('role') not in ['sales','admin']: return blocked_msg("MD & Manager cannot settle Debtors. Only Sales & Admin.")
    conn=get_db(); r=conn.execute("SELECT * FROM debtors WHERE id=? AND shop_id=?",(did,session.get('shop_id'))).fetchone()
    if not r: return "Debtor not found"
    bal=float(safe(r,'amount') or 0)-float(safe(r,'paid_amount') or 0)
    if request.method=="POST":
        amt=_f(request.form.get("amount"))
        if amt<=0 or amt>bal: return f"Amount must be 1 to {bal}. <a href='/shop'>Go Back</a>"
        new_paid=float(safe(r,'paid_amount') or 0)+amt; status='Paid' if new_paid>=float(safe(r,'amount') or 0)-0.01 else 'Partially Paid'
        conn.execute("UPDATE debtors SET paid_amount=?, status=? WHERE id=?",(new_paid,status,did)); conn.commit()
        return STYLE+top("Debtor Settled","")+f"<div class='card'><h3>✅ {'Full' if status=='Paid' else 'Partial'} Settlement: {fmt(amt)} | Balance Now {fmt(float(safe(r,'amount') or 0)-new_paid)}</h3><a href='/debtor-whatsapp/{did}'><button class='green'>📲 Notify MD & Manager</button></a><br><br><a href='/shop'>Go Back</a></div>"+end()
    return STYLE+top("Settle Debtor — Full / Partial","")+f"""<div class="card"><p><b>{r['name']}</b> — Total {fmt(r['amount'])} | Paid {fmt(safe(r,'paid_amount'))} | Balance {fmt(bal)} | Timeline {r['timeframe']}</p><form method="post"><label>Amount To Pay Now (Full or Partial)</label><input name="amount" type="number" step="any" max="{bal}" required><p class="muted">Enter full balance {fmt(bal)} for Full, or less for Partial.</p><button class="green">Settle Now</button></form></div>"""+end()

@app.route("/settle_debtor/<int:did>")
def settle_debtor(did): return redirect(f"/settle_debtor_form/{did}")

@app.route("/add_creditor", methods=["POST"])
def add_creditor():
    if session.get('role') not in ['manager','admin']: return blocked_msg("Only Manager/Admin can add creditor.")
    reason=request.form.get("reason","") or request.form.get("item","")
    conn=get_db(); conn.execute("INSERT INTO creditors (shop_id, branch_id, name, amount, phone, item, reason, status, timeframe, paid_amount, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),request.form.get("name"),_f(request.form.get("amount")),request.form.get("phone",""),request.form.get("item",""),reason,"Owing",request.form.get("timeframe",""),0,session.get('username'),session.get('role'),today_str())); conn.commit()
    last=conn.execute("SELECT id FROM creditors WHERE shop_id=? ORDER BY id DESC LIMIT 1",(session.get('shop_id'),)).fetchone(); nid=last["id"] if last else 0
    notify_connect("New Creditor", f"{request.form.get('name')} is owed {fmt(_f(request.form.get('amount')))} for {request.form.get('item','')}")
    return STYLE+top("Creditor Added","")+f"<div class='card'><h3>✅ Creditor Added</h3><a href='/creditor-whatsapp/{nid}'><button class='green'>📲 Notify MD & Manager (Creditor)</button></a><br><br><a href='/shop'>Go Back</a></div>"+end()

@app.route("/settle_creditor_form/<int:cid>", methods=["GET","POST"])
def settle_creditor_form(cid):
    if session.get('role') not in ['manager','admin']: return blocked_msg("MD cannot settle Creditors. Only Manager & Admin.")
    conn=get_db(); r=conn.execute("SELECT * FROM creditors WHERE id=? AND shop_id=?",(cid,session.get('shop_id'))).fetchone()
    if not r: return "Creditor not found"
    bal=float(safe(r,'amount') or 0)-float(safe(r,'paid_amount') or 0)
    if request.method=="POST":
        amt=_f(request.form.get("amount"))
        if amt<=0 or amt>bal: return f"Amount must be 1 to {bal}. <a href='/shop'>Go Back</a>"
        new_paid=float(safe(r,'paid_amount') or 0)+amt; status='Paid' if new_paid>=float(safe(r,'amount') or 0)-0.01 else 'Partially Paid'
        conn.execute("UPDATE creditors SET paid_amount=?, status=? WHERE id=?",(new_paid,status,cid)); conn.commit()
        return STYLE+top("Creditor Settled","")+f"<div class='card'><h3>✅ {'Full' if status=='Paid' else 'Partial'} Settlement: {fmt(amt)} | Balance Now {fmt(float(safe(r,'amount') or 0)-new_paid)}</h3><a href='/creditor-whatsapp/{cid}'><button class='green'>📲 Notify MD & Manager</button></a><br><br><a href='/shop'>Go Back</a></div>"+end()
    return STYLE+top("Settle Creditor — Full / Partial","")+f"""<div class="card"><p><b>{r['name']}</b> — Total {fmt(r['amount'])} | Paid {fmt(safe(r,'paid_amount'))} | Balance {fmt(bal)} | Timeline {r['timeframe']}</p><form method="post"><label>Amount To Pay Now (Full or Partial)</label><input name="amount" type="number" step="any" max="{bal}" required><p class="muted">Enter full balance {fmt(bal)} for Full, or less for Partial.</p><button class="green">Settle Now</button></form></div>"""+end()

@app.route("/settle_creditor/<int:cid>")
def settle_creditor(cid): return redirect(f"/settle_creditor_form/{cid}")

@app.route("/add_expense", methods=["POST"])
def add_expense():
    if session.get('role')!='admin': return blocked_msg("Manager must send Expense Request to MD. Only Admin direct.")
    conn=get_db(); conn.execute("INSERT INTO expenses (shop_id, item, amount, note, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?)",(session.get('shop_id'),request.form.get("item"),_f(request.form.get("amount")),request.form.get("note",""),session.get('username'),session.get('role'),today_str())); conn.commit(); notify_connect("New Expense", f"{request.form.get('item')} = {fmt(_f(request.form.get('amount')))}"); return redirect("/shop")

@app.route("/add_loss", methods=["POST"])
def add_loss():
    if session.get('role') not in ['manager','admin']: return blocked_msg("Only Manager/Admin can add loss.")
    conn=get_db(); conn.execute("INSERT INTO losses (shop_id, branch_id, item, amount, note, reason, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),request.form.get("item"),_f(request.form.get("amount")),request.form.get("reason",""),request.form.get("reason",""),session.get('username'),session.get('role'),today_str())); conn.commit(); return redirect("/shop")

@app.route("/add_request", methods=["POST"])
def add_request():
    if session.get('role') not in ['manager','admin']: return blocked_msg("Only Manager/Admin can send request.")
    conn=get_db(); conn.execute("INSERT INTO requests (shop_id, branch_id, type, title, amount, note, items, status, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(),request.form.get("type"),request.form.get("title"),_f(request.form.get("amount")),request.form.get("note",""),request.form.get("items",""),"Pending",session.get('username'),session.get('role'),today_str())); conn.commit(); return redirect("/shop")

@app.route("/md_remark/<int:rid>", methods=["POST"])
def md_remark(rid):
    if session.get('role')!='owner': return blocked_msg("Only MD/CEO can give remark.")
    conn=get_db()
    r=conn.execute("SELECT * FROM requests WHERE id=? AND shop_id=?",(rid,session.get('shop_id'))).fetchone()
    if not r: return redirect("/shop")
    conn.execute("UPDATE requests SET owner_feedback=?, status='Approved' WHERE id=? AND shop_id=?",(request.form.get("remark",""),rid,session.get('shop_id')))
    rtype=str(safe(r,'type') or '').lower()
    if 'expense' in rtype or 'expenditure' in rtype or 'budget' in rtype or 'salary' in rtype:
        exists=conn.execute("SELECT * FROM expenses WHERE shop_id=? AND item=? AND amount=? AND date=?",(session.get('shop_id'), safe(r,'title'), float(safe(r,'amount') or 0), today_str()[:10])).fetchone()
        if not exists:
            conn.execute("INSERT INTO expenses (shop_id, branch_id, item, amount, note, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?)",(session.get('shop_id'),cur_branch_id(), f"Approved Request: {safe(r,'title')} - {safe(r,'items')}", float(safe(r,'amount') or 0), f"From Request #{rid} | MD Remark: {request.form.get('remark','')} | Note: {safe(r,'note')}", safe(r,'created_by'), safe(r,'created_by_role'), today_str()))
    conn.commit(); return redirect("/shop")

@app.route("/md_reject/<int:rid>", methods=["POST"])
def md_reject(rid):
    if session.get('role')!='owner': return blocked_msg("Only MD/CEO can reject.")
    conn=get_db(); conn.execute("UPDATE requests SET owner_feedback=?, status='Rejected' WHERE id=? AND shop_id=?",(request.form.get("remark",""),rid,session.get('shop_id'))); conn.commit(); return redirect("/shop")

@app.route("/resubmit_request/<int:rid>", methods=["POST"])
def resubmit_request(rid):
    if session.get('role') not in ['manager','admin']: return blocked_msg("Only Manager/Admin can resubmit.")
    conn=get_db(); r=conn.execute("SELECT * FROM requests WHERE id=? AND shop_id=?",(rid,session.get('shop_id'))).fetchone()
    if not r or r['status']!='Rejected': return blocked_msg("You can only resubmit after MD rejects.")
    conn.execute("UPDATE requests SET note=?, status='Pending' WHERE id=? AND shop_id=?",(request.form.get("note",""),rid,session.get('shop_id'))); conn.commit(); return redirect("/shop")

@app.route("/add_alert", methods=["POST"])
def add_alert():
    if session.get('role') not in ['manager','admin']: return blocked_msg("Only Manager/Admin can send alert.")
    exp=" ⚡ EXPEDITED / URGENT ACTION" if request.form.get("expedited") else ""
    msg=request.form.get("manager_message","")+exp
    conn=get_db(); conn.execute("INSERT INTO alert_requests (shop_id, alert_item, alert_type, manager_message, status, created_by, date) VALUES (?,?,?,?,?,?,?)",(session.get('shop_id'),request.form.get("alert_item"),request.form.get("alert_type"),msg,"Pending",session.get('username'),today_str())); conn.commit(); return redirect("/shop")

@app.route("/md_alert_remark/<int:aid>", methods=["POST"])
def md_alert_remark(aid):
    if session.get('role')!='owner': return blocked_msg("Only MD/CEO can remark on alert.")
    conn=get_db(); conn.execute("UPDATE alert_requests SET owner_remark=?, status='Reviewed' WHERE id=? AND shop_id=?",(request.form.get("remark",""),aid,session.get('shop_id'))); conn.commit(); return redirect("/shop")

@app.route("/submit_history", methods=["POST"])
def submit_history():
    if session.get('role') not in ('manager','admin'):
        return blocked_msg("Only Manager can submit history.")
    from_date = request.form.get("from_date") or ""
    to_date = request.form.get("to_date") or ""
    def g(n):
        return request.form.get(n) or "0"
    summary = f"""PERIOD: {from_date} to {to_date}\nSales: ₦{g('sales_total')} | Purchases: ₦{g('purch_total')} | Expenditures: ₦{g('0')}\nOpening Stock: ₦{g('opening_stock')} | Closing Stock: ₦{g('closing_stock')}\nCost Prices: ₦{g('cost_total')} | Selling Prices: ₦{g('selling_total')}\nDebtors: ₦{g('debtors_total')} | Creditors: ₦{g('creditors_total')}\nLoss: ₦{g('losses_total')} | Profit: ₦{g('profit_total')}\nITEMISED DETAILS:\n{request.form.get('details') or ''}"""
    conn = get_db()
    conn.execute("INSERT INTO submissions (shop_id, branch_id, period, period_label, summary, status, created_by, date) VALUES (?,?,?,?,?,?,?,?)", (session['shop_id'],cur_branch_id(), f"{from_date} to {to_date}", f"{from_date} to {to_date}", summary, "Submitted", session.get("username",""), today_str()))
    conn.commit()
    return redirect("/shop")

@app.route("/md_submission_remark/<int:sid2>", methods=["POST"])
def md_submission_remark(sid2):
    if session.get('role')!='owner': return blocked_msg("Only MD can remark on submission.")
    conn=get_db(); conn.execute("UPDATE submissions SET owner_remark=?, status='Approved' WHERE id=? AND shop_id=?",(request.form.get("remark",""),sid2,session.get('shop_id'))); conn.commit(); return redirect("/shop")

@app.route("/subscription")
def subscription():
    if session.get('role')=='sales': return blocked_msg("Salesperson cannot view subscription.")
    plans=get_plans(); html=STYLE+top("Subscription","Pay to continue using Omeyi")+f"""<div class="card" style="text-align:center"><img src="{QR_IMG}" style="width:40px;border-radius:12px;border:3px solid #fff"><p style='font-size:11px;margin:2px 0 0'><b>Scan to open Omeyi</b><br><span class="muted">{APP_URL}</span></p></div>"""
    _cur_shop = ""
    try:
        _sid2 = session.get('shop_id', 0)
        if _sid2:
            _r2 = get_db().execute("SELECT name FROM shops WHERE id=?", (_sid2,)).fetchone()
            if _r2: _cur_shop = _r2["name"]
    except: pass
    for p in plans: html+=f"""<div class="card"><b>{p['name']} - {fmt(p['amount'])}</b> - {p['days']} days<br><span class="muted">{PRICE_NOTICE}</span><br><br>Pay to: <b>{PAYMENT_BANK} - {PAYMENT_ACCOUNT} - {PAYMENT_NAME}</b><br><br><form method="POST" action="/subscription/pay"><input type="hidden" name="plan" value="{p['name']}"><label>Payer Full Name *</label><input name="payer_name" placeholder="e.g. Chidi Okafor" required><label>Shop Payment Is For *</label><input name="payer_shop" value="{_cur_shop}" placeholder="e.g. Chidi Chemist" required><button class="green" style="margin-top:10px">I Have Paid For {p['name']}</button></form></div>"""

    html+=f"""<div class="card"><b>How to pay:</b><br>1. Transfer to {PAYMENT_BANK} <b>{PAYMENT_ACCOUNT}</b> ({PAYMENT_NAME})<br>2. Click I Have Paid<br>3. Super Admin will confirm it.</div><a href="/shop">Go Back</a>"""+end(); return html

@app.route("/subscription/pay", methods=["GET","POST"])
def sub_pay():
    plan = request.form.get('plan','') or request.args.get('plan','')
    payer_name = request.form.get('payer_name','').strip()
    payer_shop = request.form.get('payer_shop','').strip()
    shop_id = session.get('shop_id', 0)
    shop_name = ""
    try:
        conn=get_db()
        conn.execute("CREATE TABLE IF NOT EXISTS subscription_payments (id INTEGER PRIMARY KEY, shop_id INTEGER, shop_name TEXT, plan TEXT, amount REAL, status TEXT DEFAULT 'Pending', date TEXT)")
        conn.commit()
        if shop_id:
            r=conn.execute("SELECT * FROM shops WHERE id=?",(shop_id,)).fetchone()
            if r: shop_name=r["name"]
        plans=get_plans(); amt=0
        for p in plans:
            if p["name"]==plan: amt=p["amount"]
        try: conn.execute("ALTER TABLE subscription_payments ADD COLUMN payer_name TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE subscription_payments ADD COLUMN payer_shop TEXT"); conn.commit()
        except: pass
        _save_shop = payer_shop or shop_name
        conn.execute("INSERT INTO subscription_payments (shop_id, shop_name, plan, amount, status, date, payer_name, payer_shop) VALUES (?,?,?,?,?,?,?,?)",(shop_id,_save_shop,plan,amt,'Pending',today_str(),payer_name,payer_shop)); conn.commit()
    except Exception:
        pass
    msg = f"Hello Super Admin, I have paid for Omeyi Subscription. Payer: {payer_name} - Shop Payment Is For: {payer_shop} (Shop ID {shop_id}) - Plan: {plan}. Please confirm it. Thank you."
    wa = wa_link("8037372296", msg)
    return STYLE+top("Payment Submitted","")+f"""<div class="card"><h3>✅ Payment Submitted</h3><p>Plan: {plan}<br>Shop: {shop_name} (ID {shop_id})<br>Pay to: {PAYMENT_BANK} - {PAYMENT_ACCOUNT} - {PAYMENT_NAME}</p><p><b>Your payment claim has been saved.</b> Super Admin will see it on the Super Admin page.</p><a href="{wa}"><button class="green">📲 Notify Super Admin on WhatsApp</button></a><br><br><a href="/shop">Go Back</a></div>"""+end()

@app.route("/edit-subscription-prices", methods=["GET","POST"])
@app.route("/edit_subscription_prices", methods=["GET","POST"])
def edit_subscription_prices():
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    plans = get_plans()
    if request.method == "POST":
        conn = get_db()
        conn.execute("CREATE TABLE IF NOT EXISTS subscription_plans (name TEXT PRIMARY KEY, amount REAL, days INTEGER)")
        for p in plans:
            key = "price_" + p["name"]
            if key in request.form:
                try:
                    new_amount = float(request.form[key])
                    days = p.get("days", 30)
                    conn.execute("DELETE FROM subscription_plans WHERE name=?", (p["name"],))
                    conn.execute("INSERT INTO subscription_plans (name, amount, days) VALUES (?, ?, ?)", (p["name"], new_amount, days))
                    conn.commit()
                except Exception as e:
                    print("SAVE ERROR:", e)
        return redirect("/superadmin")
    html = """
    <style>
    body{font-family:Arial;background:#f2f4f7;margin:0;padding:20px}
    .card{max-width:480px;margin:40px auto;background:white;padding:25px;border-radius:12px;box-shadow:0 4px 15px rgba(0,0,0,0.1)}
    h2{text-align:center;color:#1a73e8;margin-bottom:5px}
    p{text-align:center;color:#666;font-size:14px}
    label{display:block;margin-top:18px;font-weight:bold;color:#333}
    input{width:100%;padding:12px;margin-top:6px;border:1px solid #ddd;border-radius:8px;font-size:16px;box-sizing:border-box}
    .save{width:100%;padding:13px;margin-top:25px;background:#1a73e8;color:white;border:none;border-radius:8px;font-size:16px;cursor:pointer}
    .back{display:block;text-align:center;margin-top:12px;color:#666;text-decoration:none}
    </style>
    <div class='card'>
    <h2>Edit Subscription Prices</h2>
    <form method='POST'>
    """
    for p in plans:
        html += f"<label>{p['name']} Price (₦)</label><input name='price_{p['name']}' value='{p['amount']}' type='number' step='0.01'>"
    html += "<button class='save' type='submit'>Save Prices</button><a class='back' href='/superadmin'>← Back</a></form></div>"
    return html

@app.route("/shop_settings", methods=["GET","POST"])
@app.route("/shop-settings", methods=["GET","POST"])
def shop_settings():
    if not session.get('username'): return redirect("/")
    if session.get('role') not in ['owner', 'manager','admin','superadmin']:
        return redirect("/shop")
    if session.get('role')=='superadmin': return redirect("/superadmin")
    if request.method=="POST":
        md = request.form.get("md_phone","").strip()
        mg = request.form.get("manager_phone","").strip()
        upsert_settings(session.get('shop_id'), md, mg)
        return redirect("/shop")
    c = shop_contacts(session.get('shop_id'))
    return STYLE + top("WhatsApp Settings","Notifications ONLY to MD & Manager") + f"""
    <div class="card">
      <form method="post">
        <label>MD/CEO WhatsApp Number</label>
        <input name="md_phone" value="{c.get('md_phone','')}" placeholder="e.g. 08037372296" required>
        <label>Manager WhatsApp Number</label>
        <input name="manager_phone" value="{c.get('manager_phone','')}" placeholder="e.g. 080..." required>
        <button>✅ Save Settings</button>
      </form>
      <br>
      <a href="/shop"><button class="blue">⬅️ Back To Dashboard - No Save</button></a>
    </div>
    """ + end()

def notify_page(title,msg):
    c=shop_contacts(session.get('shop_id')); links=""
    if c.get('md_phone'): links+=f"<a href='{wa_link(c['md_phone'],msg)}'><button class='green'>Send to MD/CEO on WhatsApp</button></a><br><br>"
    if c.get('manager_phone'): links+=f"<a href='{wa_link(c['manager_phone'],msg)}'><button class='blue'>Send to Manager on WhatsApp</button></a>"
    if not links: links="<p class='muted'>No WhatsApp numbers yet.</p>"
    return STYLE+top(title,"Notifications to MD & Manager ONLY")+f"<div class='card'><p>{msg}</p>{links}<br><a href='/shop'>Go Back</a></div>"+end()

@app.route("/sale-whatsapp/<int:sale_id>")
def sale_whatsapp(sale_id):
    conn=get_db(); s=conn.execute("SELECT * FROM sales WHERE id=? AND shop_id=?",(sale_id,session.get('shop_id'))).fetchone()
    if not s: return "Sale not found"
    return notify_page("WhatsApp - Sale",f"🔔 New Sale: {s['item']} x{s['qty']} = {fmt(safe(s,'total'))} | Shop {s['shop_id']} | By {s['created_by']} | {s['date']}")

@app.route("/purchase-whatsapp/<int:pid>")
def purchase_whatsapp(pid):
    conn=get_db(); s=conn.execute("SELECT * FROM purchases WHERE id=? AND shop_id=?",(pid,session.get('shop_id'))).fetchone()
    if not s: return "Purchase not found"
    return notify_page("WhatsApp - Purchase",f"🔔 New Purchase: {s['item']} x{s['qty']} = {fmt(safe(s,'total'))} | Shop {s['shop_id']} | By {s['created_by']} | {s['date']}")

@app.route("/debtor-whatsapp/<int:did>")
def debtor_whatsapp(did):
    conn=get_db(); s=conn.execute("SELECT * FROM debtors WHERE id=? AND shop_id=?",(did,session.get('shop_id'))).fetchone()
    if not s: return "Debtor not found"
    return notify_page("WhatsApp - Debtor",f"🔔 Debtor Update: {s['name']} - {fmt(safe(s,'amount'))} - {s['status']} | Shop {s['shop_id']} | {s['date']}")

@app.route("/creditor-whatsapp/<int:cid>")
def creditor_whatsapp(cid):
    conn=get_db(); s=conn.execute("SELECT * FROM creditors WHERE id=? AND shop_id=?",(cid,session.get('shop_id'))).fetchone()
    if not s: return "Creditor not found"
    return notify_page("WhatsApp - Creditor",f"🔔 Creditor Update: {s['name']} - {fmt(safe(s,'amount'))} - {s['status']} | Shop {s['shop_id']} | {s['date']}")

@app.route("/print-transactions")
def print_transactions():
    if session.get('role') not in ['owner','manager','admin']: return blocked_msg("Only MD/CEO & Manager can print.")
    sid=session.get('shop_id')
    from_date=request.args.get("from_date") or today_str()[:10]
    to_date=request.args.get("to_date") or today_str()[:10]
    if from_date > to_date:
        from_date, to_date = to_date, from_date
    def in_period(r):
        d=str(safe(r,'date') or '')[:10]
        return from_date <= d <= to_date
    conn=get_db()
    sales=[dict(r) for r in conn.execute("SELECT * FROM sales WHERE shop_id=? ORDER BY date DESC",(sid,)).fetchall()]
    purch=[dict(r) for r in conn.execute("SELECT * FROM purchases WHERE shop_id=? ORDER BY date DESC",(sid,)).fetchall()]
    debt=[dict(r) for r in conn.execute("SELECT * FROM debtors WHERE shop_id=? ORDER BY date DESC",(sid,)).fetchall()]
    cred=[dict(r) for r in conn.execute("SELECT * FROM creditors WHERE shop_id=? ORDER BY date DESC",(sid,)).fetchall()]
    exps=[dict(r) for r in conn.execute("SELECT * FROM expenses WHERE shop_id=? ORDER BY date DESC",(sid,)).fetchall()]
    loss=[dict(r) for r in conn.execute("SELECT * FROM losses WHERE shop_id=? ORDER BY date DESC",(sid,)).fetchall()]
    sales_p=[r for r in sales if in_period(r)]; purch_p=[r for r in purch if in_period(r)]
    debt_p=[r for r in debt if in_period(r)]; cred_p=[r for r in cred if in_period(r)]
    exps_p=[r for r in exps if in_period(r)]; loss_p=[r for r in loss if in_period(r)]
    sales_total=sum(float(safe(r,'total') or 0) for r in sales_p)
    purch_total=sum(float(safe(r,'total') or 0) for r in purch_p)
    gross=sum((float(safe(r,'selling_price') or 0)-float(safe(r,'cost_price') or 0))*float(safe(r,'qty') or 0) for r in sales_p)
    loss_total=sum(float(safe(r,'amount') or 0) for r in loss_p)
    exp_total=sum(float(safe(r,'amount') or 0) for r in exps_p)
    profit=gross-loss_total-exp_total
    debt_total=sum(float(safe(r,'amount') or 0)-float(safe(r,'paid_amount') or 0) for r in debt_p)
    cred_total=sum(float(safe(r,'amount') or 0)-float(safe(r,'paid_amount') or 0) for r in cred_p)
    items={}
    for r in purch:
        if str(safe(r,'date') or '')[:10] <= to_date:
            items.setdefault(r['item'],[0,0,float(safe(r,'cost_price') or 0),float(safe(r,'selling_price') or 0)])
            items[r['item']][0]+=float(safe(r,'qty') or 0)
    for r in sales:
        if str(safe(r,'date') or '')[:10] <= to_date:
            items.setdefault(r['item'],[0,0,0,0])
            items[r['item']][1]+=float(safe(r,'qty') or 0)
    stock_rows="".join([f"<tr><td>{k}</td><td>{v[0]-v[1]}</td><td>{fmt((v[0]-v[1])*v[2])}</td><td>{fmt((v[0]-v[1])*v[3])}</td></tr>" for k,v in items.items()])
    sales_rows = ""
    for r in sales_p:
        sales_rows += f"<tr><td>{r['item']}</td><td>{r['qty']}</td><td>{fmt(safe(r,'total'))}</td><td>{r['date']}</td><td>{r.get('created_by','')}</td></tr>"
    if not sales_rows:
        sales_rows = "<tr><td colspan='5'>No sales</td></tr>"
    purch_rows = ""
    for r in purch_p:
        purch_rows += f"<tr><td>{r['item']}</td><td>{r['qty']}</td><td>{fmt(safe(r,'total'))}</td><td>{r['date']}</td><td>{r.get('created_by','')}</td></tr>"
    if not purch_rows:
        purch_rows = "<tr><td colspan='5'>No purchases</td></tr>"
    debt_rows = ""
    for r in debt_p:
        bal = float(safe(r,'amount') or 0) - float(safe(r,'paid_amount') or 0)
        debt_rows += f"<tr><td>{r.get('name','')}</td><td>{fmt(safe(r,'amount'))}</td><td>{fmt(safe(r,'paid_amount'))}</td><td>{fmt(bal)}</td><td>{r['date']}</td></tr>"
    if not debt_rows:
        debt_rows = "<tr><td colspan='5'>No debtors</td></tr>"
    cred_rows = ""
    for r in cred_p:
        bal = float(safe(r,'amount') or 0) - float(safe(r,'paid_amount') or 0)
        cred_rows += f"<tr><td>{r.get('name','')}</td><td>{fmt(safe(r,'amount'))}</td><td>{fmt(safe(r,'paid_amount'))}</td><td>{r['date']}</td></tr>"
    if not cred_rows:
        cred_rows = "<tr><td colspan='5'>No creditors</td></tr>"
    exps_rows = ""
    for r in exps_p:
        exps_rows += f"<tr><td>{r.get('item',r.get('name',''))}</td><td>{fmt(safe(r,'amount'))}</td><td>{r['date']}</td></tr>"
    if not exps_rows:
        exps_rows = "<tr><td colspan='3'>No expenses</td></tr>"
    loss_rows = ""
    for r in loss_p:
        loss_rows += f"<tr><td>{r.get('item',r.get('name',''))}</td><td>{fmt(safe(r,'amount'))}</td><td>{r['date']}</td></tr>"
    if not loss_rows:
        loss_rows = "<tr><td colspan='3'>No losses</td></tr>"
    html = STYLE + top(f"Period Report {from_date} to {to_date}", "Only MD/CEO & Manager")
    html += f"""<div class="card"><a href="/shop"><button class="blue">Back</button></a>
    <form method="get" style="margin-top:10px"><label>From Date</label><input type="date" name="from_date" value="{from_date}" required>
    <label>To Date</label><input type="date" name="to_date" value="{to_date}" required>
    <button>View Period</button></form>
    <p><b>Showing:</b> {from_date} to {to_date}</p>
    <button onclick="window.print()">Print / Save as PDF</button><br><br>
    <table><tr><th>Sales</th><td>{fmt(sales_total)}</td></tr><tr><th>Purchases</th><td>{fmt(purch_total)}</td></tr>
    <tr><th>Gross Profit</th><td>{fmt(gross)}</td></tr><tr><th>Losses</th><td>{fmt(loss_total)}</td></tr>
    <tr><th>Expenses</th><td>{fmt(exp_total)}</td></tr><tr><th>Total Profit</th><td><b>{fmt(profit)}</b></td></tr>
    <tr><th>Debtors Balance</th><td>{fmt(debt_total)}</td></tr><tr><th>Creditors Balance</th><td>{fmt(cred_total)}</td></tr></table>
    <h3>Sales</h3><table><tr><th>Item</th><th>Qty</th><th>Total</th><th>Date</th><th>By</th></tr>{sales_rows}</table>
    <h3>Purchases</h3><table><tr><th>Item</th><th>Qty</th><th>Total</th><th>Date</th><th>By</th></tr>{purch_rows}</table>
    <h3>Debtors</h3><table><tr><th>Name</th><th>Amount</th><th>Paid</th><th>Balance</th><th>Date</th></tr>{debt_rows}</table>
    <h3>Creditors</h3><table><tr><th>Name</th><th>Amount</th><th>Paid</th><th>Balance</th><th>Date</th></tr>{cred_rows}</table>
    <h3>Expenses</h3><table><tr><th>Item</th><th>Amount</th><th>Date</th></tr>{exps_rows}</table>
    <h3>Losses</h3><table><tr><th>Item</th><th>Amount</th><th>Date</th></tr>{loss_rows}</table>
    <h3>Stock at {to_date}</h3><table><tr><th>Item</th><th>Qty Left</th><th>Cost Value</th><th>Selling Value</th></tr>{stock_rows or "<tr><td colspan='4'>No stock</td></tr>"}</table>
    <br><a href="/shop"><button class="blue">Go Back To Dashboard</button></a></div>""" + logout_bar() + end()
    return html

@app.route("/subscription-payments")
def subscription_payments():
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS subscription_payments (id INTEGER PRIMARY KEY, shop_id INTEGER, shop_name TEXT, plan TEXT, amount REAL, status TEXT DEFAULT 'Pending', date TEXT)")
        conn.commit()
        rows=conn.execute("SELECT * FROM subscription_payments ORDER BY id DESC").fetchall()
    except: rows=[]
    tr=""
    for r in rows:
        # Only Pending payments get a Confirm button
        if str(safe(r,'status') or '') == 'Pending':
            act=f"<a href='/confirm-subscription-payment/{r['id']}' onclick=\"return confirm('Confirm renewal for {safe(r,'shop_name')} - {safe(r,'plan')}?')\"><button class='small green'>Confirm Renewal</button></a>"
        else:
            act=f"<span class='muted'>{safe(r,'status')}</span>"
        tr+=f"<tr><td>{r['shop_name']} (ID {r['shop_id']})</td><td>{r['plan']}</td><td>{fmt(safe(r,'amount'))}</td><td>{r['status']}</td><td>{r['date']}</td><td>{act}</td></tr>"
    if not tr:
        tr="<tr><td colspan='6'>No payment claims yet.</td></tr>"
    return STYLE+top("Subscription Payments","Super Admin")+f"<div class='card'><table><tr><th>Shop</th><th>Plan</th><th>Amount</th><th>Status</th><th>Date</th><th>Action</th></tr>{tr}</table></div><a href='/superadmin'>Go Back</a>"+end()

@app.route("/confirm-subscription-payment/<int:pid>")
def confirm_subscription_payment(pid):
    if session.get('role')!='superadmin': return blocked_msg("Only Super Admin.")
    conn=get_db()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS subscription_payments (id INTEGER PRIMARY KEY, shop_id INTEGER, shop_name TEXT, plan TEXT, amount REAL, status TEXT DEFAULT 'Pending', date TEXT)")
        conn.commit()
        pay=conn.execute("SELECT * FROM subscription_payments WHERE id=?",(pid,)).fetchone()
    except:
        pay=None
    if not pay:
        return redirect("/subscription-payments")
    # Already confirmed - do nothing, do not double-extend
    if str(safe(pay,'status') or '') != 'Pending':
        return redirect("/subscription-payments")
    # Find plan days - Monthly 30, Quarterly 90, Yearly 365
    days=30
    for p in get_plans():
        if p["name"]==safe(pay,'plan'):
            days=int(p.get("days",30))
    # Base date: old expiry if still in future (early renewal), else today
    base=datetime.date.today()
    try:
        shop=conn.execute("SELECT * FROM shops WHERE id=?",(int(safe(pay,'shop_id') or 0),)).fetchone()
        if shop:
            old_str=str(safe(shop,'sub_expiry') or '')
            if old_str:
                old=datetime.datetime.strptime(old_str[:10], "%Y-%m-%d").date()
                if old > base:
                    base=old
    except:
        pass
    new_expiry=(base + datetime.timedelta(days=days)).isoformat()
    # Turn shop back ON + set new expiry
    conn.execute("UPDATE shops SET sub_expiry=?, is_active=1 WHERE id=?",(new_expiry, int(safe(pay,'shop_id') or 0)))
    conn.execute("UPDATE subscription_payments SET status='Confirmed' WHERE id=?",(pid,))
    conn.commit()
    return redirect("/subscription-payments")


    # ================= OMEYI EDIT FIX - Audit Trail =================
# Salesperson = Request only | Admin/Manager = Edit with reason | Owner = Edit + Approve

EDITABLE = {
    'sales': {'table':'sales', 'fields':['item','qty','price'], 'label':'Sale'},
    'purchases': {'table':'purchases', 'fields':['item','qty','cost_price','selling_price','expiry_date'], 'label':'Purchase'},
    'debtors': {'table':'debtors', 'fields':['name','amount','phone','item'], 'label':'Debtor'},
    'creditors': {'table':'creditors', 'fields':['name','amount','phone','item'], 'label':'Creditor'},
    'expenses': {'table':'expenses', 'fields':['item','amount','note'], 'label':'Expense'},
    'losses': {'table':'losses', 'fields':['item','amount','note'], 'label':'Loss'},
    'requests': {'table':'requests', 'fields':['title','amount','note','items'], 'label':'Request'},
    'submissions': {'table':'submissions', 'fields':['summary','manager_remark'], 'label':'Report / Submission'},

}

def ensure_edit_tables():
    conn = get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS edit_history (id INTEGER PRIMARY KEY, shop_id INTEGER, entry_type TEXT, entry_id INTEGER, old_value TEXT, new_value TEXT, edited_by TEXT, edited_by_role TEXT, reason TEXT, date TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS edit_requests (id INTEGER PRIMARY KEY, shop_id INTEGER, entry_type TEXT, entry_id INTEGER, field_name TEXT, old_value TEXT, requested_value TEXT, reason TEXT, status TEXT DEFAULT 'Pending', created_by TEXT, created_by_role TEXT, date TEXT DEFAULT '', owner_feedback TEXT DEFAULT '')")
    conn.commit()

def log_edit(conn, shop_id, entry_type, entry_id, old_dict, new_dict, reason):
    conn.execute("INSERT INTO edit_history (shop_id, branch_id, entry_type, entry_id, old_value, new_value, edited_by, edited_by_role, reason, date) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (shop_id, cur_branch_id, entry_type, entry_id, str(old_dict), str(new_dict), session.get('username'), session.get('role'), reason, today_str()))

def can_direct_edit(role):
    return role in ['owner','admin','manager']

@app.route("/edit/<entry_type>/<int:eid>", methods=["GET","POST"])
def edit_entry(entry_type, eid):
    if 'role' not in session: return redirect("/")
    ensure_edit_tables()
    if entry_type not in EDITABLE: return "Invalid type <a href='/shop'>Go Back</a>"
    cfg = EDITABLE[entry_type]
    sid = session.get('shop_id'); role = session.get('role')
    conn = get_db()
    row = conn.execute(f"SELECT * FROM {cfg['table']} WHERE id=? AND shop_id=?", (eid, sid)).fetchone()
    if not row: return "Not found <a href='/shop'>Go Back</a>"
    old = dict(row)

    # SALESPERSON: cannot edit directly - only request correction
    if role == 'sales':
        if entry_type not in ['sales','debtors']:
            return blocked_msg("Salesperson can only request correction for Sales & Debtors.")
        if request.method == "POST":
            field = request.form.get("field_name")
            new_val = request.form.get("new_value","").strip()
            reason = request.form.get("reason","").strip()
            if not field or not new_val or not reason:
                return "Fill field, new value & reason <a href='/shop'>Go Back</a>"
            conn.execute("INSERT INTO edit_requests (shop_id, branch_id, entry_type, entry_id, field_name, old_value, requested_value, reason, created_by, created_by_role, date) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (sid, cur_branch_id, entry_type, eid, field, str(old.get(field,'')), new_val, reason, session.get('username'), role, today_str()))
            conn.commit()
            return STYLE+top("Correction Requested","")+f"<div class='card'><h3>✅ Request sent to Owner/Admin</h3><p>{cfg['label']} #{eid}: {field} {old.get(field,'')} → {new_val}</p><a href='/shop'>Go Back</a></div>"+end()
        opts = "".join([f"<option value='{f}'>{f} (now: {old.get(f,'')})</option>" for f in cfg['fields']])
        return STYLE+top("Request Correction","")+f"""<div class='card'><p><b>{cfg['label']} #{eid}</b> - You cannot edit directly. Request correction.</p>
        <form method='post'><label>Field to correct</label><select name='field_name'>{opts}</select>
        <label>Correct Value</label><input name='new_value' required>
        <label>Why? (Reason)</label><input name='reason' placeholder='e.g. Wrong price entered' required>
        <button class='orange'>Send Request</button></form></div>"""+end()

    # ADMIN / MANAGER / OWNER: direct edit with reason + audit log
    if not can_direct_edit(role):
        return blocked_msg("You cannot edit this entry.")
    if request.method == "POST":
        reason = request.form.get("reason","").strip()
        if not reason: return "Reason is required <a href='/shop'>Go Back</a>"
        new = {}
        updates = []
        params = []
        for f in cfg['fields']:
            v = request.form.get(f)
            if v is None: continue
            # keep numbers as numbers
            if f in ['qty','price','cost_price','selling_price','amount']:
                try: v = float(v)
                except: v = 0
            new[f] = v
            updates.append(f"{f}=?")
            params.append(v)
        # recalculate total for sales / purchases
        if entry_type == 'sales' and 'qty' in new and 'price' in new:
            new['total'] = float(new['qty'])*float(new['price'])
            updates.append("total=?"); params.append(new['total'])
        if entry_type == 'purchases' and 'qty' in new and 'cost_price' in new:
            new['total'] = float(new['qty'])*float(new['cost_price'])
            updates.append("total=?"); params.append(new['total'])
        if not updates: return redirect("/shop")
        params.extend([eid, sid])
        conn.execute(f"UPDATE {cfg['table']} SET {', '.join(updates)} WHERE id=? AND shop_id=?", tuple(params))
        log_edit(conn, sid, entry_type, eid, {k: old.get(k) for k in new}, new, reason)
        conn.commit()
        return STYLE+top("Edited","")+f"<div class='card'><h3>✅ {cfg['label']} corrected & logged</h3><p>Reason: {reason}</p><a href='/edit-history'>View Edit History</a> | <a href='/shop'>Go Back</a></div>"+end()

    # GET - show edit form with old values
    inputs = ""
    for f in cfg['fields']:
        inputs += f"<label>{f} (old: {old.get(f,'')})</label><input name='{f}' value='{old.get(f,'')}' required>"
    return STYLE+top(f"Edit {cfg['label']} #{eid}","")+f"""<div class='card'><form method='post'>{inputs}
    <label>Reason for edit - REQUIRED</label><input name='reason' placeholder='e.g. Wrong price entered' required>
    <button class='green'>Save Correction</button></form>
    <p class='muted'>This edit will be saved in Edit History. Nothing is deleted.</p></div>"""+end()

@app.route("/edit-history")
def edit_history():
    if session.get('role') not in ['owner','manager','admin']: return blocked_msg("Only MD/CEO, Manager & Admin can see Edit History.")
    ensure_edit_tables()
    conn = get_db()
    rows = conn.execute("SELECT * FROM edit_history WHERE shop_id=? ORDER BY id DESC LIMIT 100", (session.get('shop_id'),)).fetchall()
    reqs = conn.execute("SELECT * FROM edit_requests WHERE shop_id=? ORDER BY id DESC LIMIT 50", (session.get('shop_id'),)).fetchall()
    h = ""
    for r in rows:
        h += f"<div class='row-card'><div><b>{r['entry_type']} #{r['entry_id']}</b><br><span class='muted'>By {r['edited_by']} ({r['edited_by_role']}) - {r['date']}<br>Reason: {r['reason']}<br>Old: {r['old_value']}<br>New: {r['new_value']}</span></div></div>"
    q = ""
    for r in reqs:
        btn = ""
        if session.get('role') == 'owner' and r['status'] == 'Pending':
            btn = f"<form method='post' action='/approve-edit-request/{r['id']}' style='display:inline'><button class='small green'>Approve & Apply</button></form> <form method='post' action='/reject-edit-request/{r['id']}' style='display:inline'><button class='small red'>Reject</button></form>"
        q += f"<div class='row-card'><div><b>{r['entry_type']} #{r['entry_id']} - {r['field_name']}</b><br><span class='muted'>From {r['created_by']} - {r['old_value']} → {r['requested_value']}<br>Reason: {r['reason']} | Status: {r['status']}</span></div><div>{btn}</div></div>"
    return STYLE+top("Edit History & Requests","Audit Trail - Nothing is deleted")+f"<div class='section'>Correction Requests</div>{q or '<p class=muted>No requests</p>'}<div class='section'>Edit History</div>{h or '<p class=muted>No edits yet</p>'}<a href='/shop'>Go Back</a>"+end()

@app.route("/approve-edit-request/<int:rid>", methods=["POST"])
def approve_edit_request(rid):
    if session.get('role') != 'owner': return blocked_msg("Only MD/CEO can approve.")
    ensure_edit_tables()
    conn = get_db(); sid = session.get('shop_id')
    r = conn.execute("SELECT * FROM edit_requests WHERE id=? AND shop_id=?", (rid, sid)).fetchone()
    if not r or r['status'] != 'Pending': return redirect("/edit-history")
    cfg = EDITABLE.get(r['entry_type'])
    if not cfg: return redirect("/edit-history")
    row = conn.execute(f"SELECT * FROM {cfg['table']} WHERE id=? AND shop_id=?", (r['entry_id'], sid)).fetchone()
    if row:
        old = dict(row); f = r['field_name']; v = r['requested_value']
        if f in ['qty','price','cost_price','selling_price','amount']:
            try: v = float(v)
            except: v = 0
        conn.execute(f"UPDATE {cfg['table']} SET {f}=? WHERE id=? AND shop_id=?", (v, r['entry_id'], sid))
        log_edit(conn, sid, r['entry_type'], r['entry_id'], {f: old.get(f)}, {f: v}, f"Approved request: {r['reason']}")
    conn.execute("UPDATE edit_requests SET status='Approved' WHERE id=?", (rid,)); conn.commit()
    return redirect("/edit-history")

@app.route("/reject-edit-request/<int:rid>", methods=["POST"])
def reject_edit_request(rid):
    if session.get('role') != 'owner': return blocked_msg("Only MD/CEO can reject.")
    conn = get_db()
    conn.execute("UPDATE edit_requests SET status='Rejected' WHERE id=? AND shop_id=?", (rid, session.get('shop_id'))); conn.commit()
    return redirect("/edit-history")
# ================= END OMEYI EDIT FIX =================

def html_page(body):
    return STYLE+top("Correct An Entry", "Fix a mistake - nothing is deleted")+"<div style='padding:10px 18px'><a href='/shop'>← Back to Dashboard</a></div>"+body

@app.route("/correct")
def correct_page():
    if 'role' not in session:
        return redirect("/")
    shop_id = session.get('shop_id')
    role = session.get('role')

    # --- NEW: which type is selected? ---
    selected = request.args.get("type", "purchases")
    if selected not in EDITABLE:
        selected = "purchases"

    # --- show ALL editable types, not just 2 ---
    opts = ""
    for k in EDITABLE.keys():
        sel = "selected" if k == selected else ""
        opts += f"<option value='{k}' {sel}>{k.title()}</option>"

    cfg = EDITABLE[selected]

    table = cfg["table"]

    conn = get_db()
    # Last 30 entries for THIS shop, newest first - ID is in front
    rows = conn.execute(
        f"SELECT * FROM {table} WHERE shop_id=? ORDER BY id DESC LIMIT 30",
        (shop_id,)
    ).fetchall()
    conn.close()

    # --- Build the list rows ---
    list_html = ""
    for r in rows:
        # Show whatever name field this table has
        name = r["item"] if "item" in r.keys() else r["name"] if "name" in r.keys() else r["title"] if "title" in r.keys() else r["summary"] if "summary" in r.keys() else ""
        qty = r["qty"] if "qty" in r.keys() else r["amount"] if "amount" in r.keys() else ""
        list_html += f"""
        <tr>
          <td><b>{r['id']}</b></td>
          <td>{name}</td>
          <td>{qty}</td>
          <td><a href='/edit/{selected}/{r['id']}'>Edit</a></td>
        </tr>
        """

    if not list_html:
        list_html = "<tr><td colspan='4'>No entries yet for this type.</td></tr>"

    return html_page(f"""
    <h3>Correct An Entry</h3>
    <div class='card'>
      <form method='GET' action='/correct'>
        <label>What do you want to correct?</label>
        <select name='type' onchange='this.form.submit()'>{opts}</select>
      </form>
      <p style='font-size:13px;color:#666'>Pick a type above, then click Edit on the entry below. No need to type ID.</p>
      <table border='1' cellpadding='6' style='width:100%;border-collapse:collapse'>
        <tr><th>ID</th><th>Item / Name</th><th>Qty / Amount</th><th></th></tr>
        {list_html}
      </table>
    </div>
    """)
  # ===== SECRET BACKROOM - SHOP BACKUP + RESTORE - BY LINK ONLY, NO BUTTONS =====
SHOP_BACKUP_KEY = "omeyi-admin-123"
SHOP_ALL_TABLES = ["shops","users","sales","purchases","debtors","creditors","losses","expenses","requests","submissions","alert_requests","shop_settings","subscription_plans","app_settings","business_news","referrals","referral_earnings","referral_withdrawals","edit_history","edit_requests","sponsor_analytics","subscription_payments"]

@app.route("/backup")
def shop_backup():
    if request.args.get("key") != SHOP_BACKUP_KEY:
        return redirect("/")
    conn = get_db()
    data = {"app": "Omeyi Shop", "date": today_str(), "tables": {}}
    for t in SHOP_ALL_TABLES:
        try:
            rows = conn.execute("SELECT * FROM " + t).fetchall()
            data["tables"][t] = [dict(r) for r in rows]
        except Exception as e:
            data["tables"][t] = []
    try: conn.close()
    except: pass
    j = json.dumps(data, default=str, indent=2)
    fname = f"shop_backup_{today_str()}.json"
    return Response(j, mimetype="application/json", headers={"Content-Disposition": f"attachment; filename={fname}"})

@app.route("/restore-backup", methods=["GET","POST"])
def shop_restore_backup():
    if request.args.get("key") != SHOP_BACKUP_KEY:
        return redirect("/")
    if request.method == "POST":
        f = request.files.get("backup_file")
        if not f:
            return "No file selected."
        try:
            data = json.loads(f.read().decode("utf-8"))
            tables = data.get("tables", data) if isinstance(data, dict) else {}
            conn = get_db()
            for t in SHOP_ALL_TABLES:
                rows = tables.get(t, [])
                if not isinstance(rows, list): continue
                try: conn.execute("DELETE FROM " + t)
                except: continue
                for row in rows:
                    if not isinstance(row, dict) or not row: continue
                    cols = list(row.keys())
                    vals = [row[c] for c in cols]
                    ph = ",".join(["?"]*len(cols))
                    try:
                        conn.execute(f"INSERT INTO {t} ({','.join(cols)}) VALUES ({ph})", tuple(vals))
                    except Exception as e:
                        print("RESTORE SKIP", t, e)
                try: conn.commit()
                except: pass
            try: conn.close()
            except: pass
            return "<div style='font-family:system-ui;padding:20px'><h2>Shop Backup Restored ✅</h2><p>All shop data is back. Please login again.</p><a href='/'>Login</a></div>"
        except Exception as e:
            return f"Restore failed: {e}"
    return "<div style='font-family:system-ui;padding:20px'><h2>📤 Restore Shop Backup</h2><p>Choose the shop_backup_...json file you downloaded from your Backup link.</p><form method='post' enctype='multipart/form-data'><input type='file' name='backup_file' accept='.json' required><br><br><button style='background:#dc2626;color:#fff;padding:12px 20px;border:0;border-radius:8px;font-weight:700'>Restore Backup</button></form></div>"
# ===== A1-A4: ALERTS & CONNECT CONTACTS =====
@app.route("/alerts-contacts", methods=["GET", "POST"])
def alerts_contacts():
    if not session.get("shop_id"):
        return redirect("/")
    if session.get("role") not in ["owner", "manager", "admin"]:
        return blocked_msg("Only MD/CEO and Managers can view staff contacts.")
    conn = get_db()
    for col in ["phone TEXT DEFAULT ''", "alert_phone TEXT DEFAULT ''",
                "email TEXT DEFAULT ''", "whatsapp_ok INTEGER DEFAULT 0",
                "whatsapp_date TEXT DEFAULT ''"]:
        try:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col}")
            conn.commit()
        except:
            pass
    sid = session.get("shop_id")
    msg = ""
    if request.method == "POST":
        uid = request.form.get("user_id")
        phone = request.form.get("phone", "").strip()
        alert_phone = request.form.get("alert_phone", "").strip()
        email = request.form.get("email", "").strip()
        wa_ok = 1 if request.form.get("whatsapp_ok") else 0
        u = conn.execute("SELECT * FROM users WHERE id=? AND shop_id=?", (uid, sid)).fetchone()
        if u and u["role"] in ["owner", "manager"] and not phone:
            msg = f"⚠️ {u['name']} is {display_role(u['role'])}, login phone is required."
        elif u and u["role"] in ["owner", "manager"] and not email:
            msg = f"⚠️ {u['name']} is {display_role(u['role'])}, email is required."
        elif u:
            wa_date = safe(u, "whatsapp_date") or ""
            if wa_ok and not wa_date:
                wa_date = today_str()
            if not wa_ok:
                wa_date = ""
            conn.execute("UPDATE users SET phone=?, alert_phone=?, email=?, whatsapp_ok=?, whatsapp_date=? WHERE id=? AND shop_id=?",
                         (phone, alert_phone, email, wa_ok, wa_date, uid, sid))
            conn.commit()
            msg = f"✅ Saved for {u['name']}."
    shop = conn.execute("SELECT * FROM shops WHERE id=?", (sid,)).fetchone()
    settings = conn.execute("SELECT * FROM shop_settings WHERE shop_id=?", (sid,)).fetchone()
    staff = conn.execute(
        "SELECT * FROM users WHERE shop_id=? ORDER BY CASE role WHEN 'owner' THEN 0 WHEN 'manager' THEN 1 WHEN 'admin' THEN 2 ELSE 3 END, name",
        (sid,)).fetchall()
    rows = ""
    for u in staff:
        phone = safe(u, "phone") or ""
        if not phone and u["role"] == "owner":
            phone = safe(settings, "md_phone") or safe(shop, "phone") or ""
        if not phone and u["role"] == "manager":
            phone = safe(settings, "manager_phone") or ""
        req = "required" if u["role"] in ["owner", "manager"] else ""
        req_note = " (required)" if req else " (optional)"
        wa_checked = "checked" if safe(u, "whatsapp_ok") else ""
        wa_note = f" <span class='muted'>(given {safe(u,'whatsapp_date')})</span>" if safe(u, "whatsapp_ok") and safe(u, "whatsapp_date") else ""
        rows += (f"<div class='card'><b>{u['name']}</b> "
                 f"<span class='muted'>({display_role(u['role'])})</span><br>"
                 f"<span class='muted'>Username: {u['username']}</span>"
                 f"<form method='post'>"
                 f"<input type='hidden' name='user_id' value='{u['id']}'>"
                 f"<label>Login Phone{req_note}</label>"
                 f"<input name='phone' value='{phone}' placeholder='e.g. 08031234567' {req}>"
                 f"<label>Alert Phone (leave blank if same as login phone)</label>"
                 f"<input name='alert_phone' value='{safe(u,'alert_phone') or ''}' placeholder='Same as login phone'>"
                 f"<label>Email{req_note}</label>"
                 f"<input name='email' type='email' value='{safe(u,'email') or ''}' placeholder='e.g. name@gmail.com' {req}>"
                 f"<label style='display:block;margin:10px 0'>"
                 f"<input type='checkbox' name='whatsapp_ok' value='1' {wa_checked} style='width:auto'> "
                 f"Permission to send WhatsApp messages{wa_note}</label>"
                 f"<button class='green'>Save {u['name']}</button>"
                 f"</form></div>")
    if not staff:
        rows = "<div class='card'>No staff found for this shop.</div>"
    return (STYLE + top("Alerts & Connect Contacts", shop["name"] if shop else "")
            + (f"<div class='card'><b>{msg}</b></div>" if msg else "")
            + f"<div class='card'><b>👥 All Staff ({len(staff)})</b><br>"
              f"<span class='muted'>Confirm phone and email for alerts. "
              f"MD/CEO and Managers must have both, other staff optional.</span></div>"
            + rows
            + "<div class='card'><a href='/shop'><button class='blue'>Back to Shop</button></a></div>"
            + end())
# ===== END A1-A4 =====
# ===== A5: STAFF PROMPT ON LOGIN =====
@app.before_request
def prompt_missing_details():
    if request.path != "/shop" or request.method != "GET":
        return None
    if not session.get("shop_id") or session.get("role") == "superadmin":
        return None
    if session.get("details_prompted"):
        return None
    try:
        conn = get_db()
        u = conn.execute("SELECT * FROM users WHERE username=? AND shop_id=?",
                         (session.get("username"), session.get("shop_id"))).fetchone()
        if u and (not (safe(u, "phone") or "").strip() or not (safe(u, "email") or "").strip()):
            session["details_prompted"] = 1
            return redirect("/complete-details")
    except:
        pass
    return None

@app.route("/complete-details", methods=["GET", "POST"])
def complete_details():
    if not session.get("shop_id"):
        return redirect("/")
    conn = get_db()
    for col in ["phone TEXT DEFAULT ''", "alert_phone TEXT DEFAULT ''",
                "email TEXT DEFAULT ''", "whatsapp_ok INTEGER DEFAULT 0",
                "whatsapp_date TEXT DEFAULT ''"]:
        try:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col}")
            conn.commit()
        except:
            pass
    u = conn.execute("SELECT * FROM users WHERE username=? AND shop_id=?",
                     (session.get("username"), session.get("shop_id"))).fetchone()
    if not u:
        return redirect("/shop")
    msg = ""
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        alert_phone = request.form.get("alert_phone", "").strip()
        email = request.form.get("email", "").strip()
        wa_ok = 1 if request.form.get("whatsapp_ok") else 0
        if u["role"] in ["owner", "manager"] and not phone:
            msg = "⚠️ Your role requires a login phone."
        elif u["role"] in ["owner", "manager"] and not email:
            msg = "⚠️ Your role requires an email."
        else:
            wa_date = safe(u, "whatsapp_date") or ""
            if wa_ok and not wa_date:
                wa_date = today_str()
            if not wa_ok:
                wa_date = ""
            conn.execute("UPDATE users SET phone=?, alert_phone=?, email=?, whatsapp_ok=?, whatsapp_date=? WHERE id=?",
                         (phone, alert_phone, email, wa_ok, wa_date, u["id"]))
            conn.commit()
            return redirect("/shop")
    req = "required" if u["role"] in ["owner", "manager"] else ""
    req_note = " (required)" if req else " (optional)"
    wa_checked = "checked" if safe(u, "whatsapp_ok") else ""
    return (STYLE + top("Complete Your Details", session.get("name") or "")
            + (f"<div class='card'><b>{msg}</b></div>" if msg else "")
            + f"<div class='card'><b>👋 {u['name']}</b> "
              f"<span class='muted'>({display_role(u['role'])})</span><br>"
              f"<span class='muted'>Please complete your contact details so alerts can reach you. "
              f"Only your own details are shown here.</span>"
              f"<form method='post'>"
              f"<label>Login Phone{req_note}</label>"
              f"<input name='phone' value='{safe(u,'phone') or ''}' placeholder='e.g. 08031234567' {req}>"
              f"<label>Alert Phone (leave blank if same as login phone)</label>"
              f"<input name='alert_phone' value='{safe(u,'alert_phone') or ''}' placeholder='Same as login phone'>"
              f"<label>Email{req_note}</label>"
              f"<input name='email' type='email' value='{safe(u,'email') or ''}' placeholder='e.g. name@gmail.com' {req}>"
              f"<label style='display:block;margin:10px 0'>"
              f"<input type='checkbox' name='whatsapp_ok' value='1' {wa_checked} style='width:auto'> "
              f"Permission to send WhatsApp messages</label>"
              f"<button class='green'>Save My Details</button>"
              f"</form><br>"
              f"<a href='/shop'><button class='blue'>Skip For Now</button></a></div>"
            + end())
# ===== END A5 =====
# ===== B1: ALERT LOG =====
def ensure_alert_log(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS alert_log(id INTEGER PRIMARY KEY, shop_id INTEGER, user_id INTEGER DEFAULT 0, channel TEXT DEFAULT '', recipient TEXT DEFAULT '', subject TEXT DEFAULT '', message TEXT DEFAULT '', status TEXT DEFAULT '', created_at TEXT DEFAULT '')")
    conn.commit()

def log_alert(conn, shop_id, user_id, channel, recipient, subject, message, status):
    try:
        ensure_alert_log(conn)
        conn.execute("INSERT INTO alert_log(shop_id,user_id,channel,recipient,subject,message,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
                     (shop_id, user_id or 0, channel, recipient, subject, message, status, today_str()))
        conn.commit()
    except:
        pass

@app.route("/alert-log")
def alert_log_page():
    if not session.get("shop_id"):
        return redirect("/")
    if session.get("role") not in ["owner", "manager", "admin"]:
        return blocked_msg("Only MD/CEO and Managers can view the alert log.")
    try:
        conn = get_db()
        ensure_alert_log(conn)
        sid = session.get("shop_id")
        rows_data = conn.execute("SELECT * FROM alert_log WHERE shop_id=? ORDER BY id DESC LIMIT 100", (sid,)).fetchall()
        rows = ""
        for r in rows_data:
            rows += (f"<div class='card'><b>{safe(r,'channel')}</b> to {safe(r,'recipient')} "
                     f"<span class='muted'>({safe(r,'status')}, {safe(r,'created_at')})</span><br>"
                     f"<b>{safe(r,'subject')}</b><br>{safe(r,'message')}</div>")
        if not rows:
            rows = "<div class='card'>No alerts sent yet. When alerts go out, they will be recorded here.</div>"
        return (STYLE + top("Alert Log", "")
                + rows
                + "<div class='card'><a href='/alerts-contacts'><button class='blue'>Back to Alerts & Connect</button></a></div>"
                + end())
    except Exception as e:
        return STYLE + top("Alert Log", "") + f"<div class='card'>⚠️ Alert log error: {e}</div>" + end()
# ===== END B1 =====

# ===== END SHOP BACKUP =====  
@app.route('/connect-login', methods=['POST','OPTIONS'])
@app.route('/connect-login', methods=['POST','OPTIONS'])
def connect_login():
    cors={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type','Access-Control-Allow-Methods':'POST,OPTIONS'}
    if request.method=='OPTIONS': return ('',204,cors)
    d=request.get_json(silent=True) or {}
    ident=str(d.get('phone') or d.get('username') or '').strip()
    pw=str(d.get('password',''))
    phone=''.join(c for c in ident if c.isdigit())
    variants={phone}
    if phone.startswith('234'): variants.add('0'+phone[3:])
    if phone.startswith('0'): variants.add('234'+phone[1:])
    conn=get_db()
    # 1) MD/CEO by shop phone (unchanged behaviour)
    for v in variants:
        if not v: continue
        s=conn.execute("SELECT * FROM shops WHERE phone=?",(v,)).fetchone()
        if not s:
            r=conn.execute("SELECT shop_id FROM shop_settings WHERE md_phone=?",(v,)).fetchone()
            if r: s=conn.execute("SELECT * FROM shops WHERE id=?",(r['shop_id'],)).fetchone()
        if s and check_pw(pw, safe(s,'admin_pass')):
            return (json.dumps({'ok':True,'shop_id':str(s['id']),'shop_name':s['name'],'shop_type':safe(s,'shop_type') or '','md_name':s['admin_user'],'name':s['admin_user'],'username':s['admin_user'],'role':'owner'}),200,{**cors,'Content-Type':'application/json'})
    # 2) Staff (Manager/Admin/Salesperson) by Shop username or phone
    rows=[]
    try: rows=conn.execute("SELECT * FROM users WHERE username=?",(ident,)).fetchall()
    except: rows=[]
    if not rows and phone:
        for v in variants:
            try: rows+=conn.execute("SELECT * FROM users WHERE phone=?",(v,)).fetchall()
            except: pass
    for u in rows:
        if check_pw(pw, safe(u,'password')):
            s=conn.execute("SELECT * FROM shops WHERE id=?",(u['shop_id'],)).fetchone()
            return (json.dumps({'ok':True,'shop_id':str(u['shop_id']),'shop_name':(s['name'] if s else ''),'shop_type':(safe(s,'shop_type') if s else '') or '','md_name':u['name'],'name':u['name'],'username':u['username'],'role':u['role'],'email':safe(u,'email') or '','phone':safe(u,'phone') or ''}),200,{**cors,'Content-Type':'application/json'})
    return (json.dumps({'ok':False}),401,{**cors,'Content-Type':'application/json'})
    # ===== CONNECT PROMPT (ALL ROLES) =====
@app.route('/connect-open')
def connect_open():
    resp=redirect('https://omeyi-connect.onrender.com')
    try:
        conn=get_db(); cur=conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS connect_clicks(id SERIAL PRIMARY KEY, shop_id INTEGER, username TEXT, role TEXT, clicked_at TEXT)")
        cur.execute("INSERT INTO connect_clicks(shop_id,username,role,clicked_at) VALUES(%s,%s,%s,%s)",
                     (session.get('shop_id'),session.get('username'),session.get('actual_role') or session.get('role'),today_str()))
        conn.commit()
    except: pass
    resp.set_cookie('connect_joined','1',max_age=60*60*24*365)
    return resp

@app.route('/connect-later')
def connect_later():
    resp=redirect('/shop')
    resp.set_cookie('connect_later','1',max_age=60*60*24*3)
    return resp

@app.after_request
def connect_prompt_inject(resp):
    try:
        if request.path != "/shop" or request.method != "GET":
            return resp
        if not session.get("shop_id") or session.get("role") == "superadmin":
            return resp
        if request.cookies.get('connect_joined') or request.cookies.get('connect_later'):
            return resp
        if resp.mimetype != "text/html":
            return resp
        role = session.get("actual_role") or session.get("role")
        msgs = {
            "owner": "Get shop alerts and announcements on Connect",
            "manager": "Get daily shop updates and alerts on Connect",
            "admin": "Stay updated with shop records and announcements",
            "sales": "Receive shop messages and updates on Connect",
        }
        msg = msgs.get(role, "Join Connect for shop messages and updates")
        card = ("<div class='card' style='border:2px solid #16a34a;background:#f0fdf4'>"
                "<b>📲 Join Omeyi Connect</b><p>" + msg + "</p>"
                "<a href='/connect-open' target='_blank'><button class='green'>Open Omeyi Connect</button></a> "
                "<a href='/connect-later'><button>Later</button></a></div>")
        html = resp.get_data(as_text=True)
        marker = "LOGOUT</button></a></div>"
        if marker in html and "Join Omeyi Connect" not in html:
            html = html.replace(marker, marker + card, 1)
            resp.set_data(html)
    except:
        pass
    return resp
# ===== END CONNECT PROMPT =====
# ===== CONNECT CLICKS REPORT (SUPERADMIN) =====
@app.route('/connect-stats')
def connect_stats():
    if session.get('role') != 'superadmin':
        return redirect('/login')
    conn=get_db(); cur=conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS connect_clicks(id SERIAL PRIMARY KEY, shop_id INTEGER, username TEXT, role TEXT, clicked_at TEXT)")
    conn.commit()
    cur.execute("SELECT shop_id, role, COUNT(*) AS clicks, MAX(clicked_at) AS last_click FROM connect_clicks GROUP BY shop_id, role ORDER BY clicks DESC")
    rows=cur.fetchall()
    def val(r,k,i):
        return r[k] if isinstance(r,dict) else r[i]
    total=sum(val(r,'clicks',2) for r in rows)
    html="<h2>📲 Connect Clicks: "+str(total)+" total</h2>"
    html+="<table border='1' cellpadding='8'><tr><th>Shop ID</th><th>Role</th><th>Clicks</th><th>Last Click</th></tr>"
    for r in rows:
        html+="<tr><td>"+str(val(r,'shop_id',0))+"</td><td>"+str(val(r,'role',1))+"</td><td>"+str(val(r,'clicks',2))+"</td><td>"+str(val(r,'last_click',3))+"</td></tr>"
    html+="</table><p><a href='/superadmin'>Back</a></p>"
    return html
# ===== END CONNECT CLICKS REPORT =====
# ===== CONNECT STATS BUTTON (SUPERADMIN) =====
@app.after_request
def connect_stats_button(resp):
    try:
        if request.path != "/superadmin" or request.method != "GET":
            return resp
        if session.get("role") != "superadmin":
            return resp
        if resp.mimetype != "text/html":
            return resp
        html = resp.get_data(as_text=True)
        if "Connect Stats" in html:
            return resp
        btn = ("<div style='text-align:center;margin:16px'>"
               "<a href='/connect-stats'><button class='green'>📲 Connect Stats</button></a></div>")
        if "</body>" in html:
            html = html.replace("</body>", btn + "</body>", 1)
        else:
            html = html + btn
        resp.set_data(html)
    except:
        pass
    return resp
# ===== END CONNECT STATS BUTTON =====
# ===== SHOP TYPES (SUPERADMIN) =====
SHOP_TYPES=["Chemists/Pharmacies","Supermarkets & Mini Marts","Beer Parlors/Gardens & Drinking Joints","Spare Parts & Auto Dealers","Boutiques & Beauty Shops","Electronics Shops","General Merchandise Shops","Provision Stores"]

@app.route('/shop-types',methods=['GET','POST'])
def shop_types():
    if session.get('role')!='superadmin':
        return redirect('/login')
    conn=get_db()
    conn.execute("ALTER TABLE shops ADD COLUMN IF NOT EXISTS shop_type TEXT")
    conn.commit()
    if request.method=='POST':
        conn.execute("UPDATE shops SET shop_type=? WHERE id=?",(request.form.get('shop_type'),request.form.get('shop_id')))
        conn.commit()
        return redirect('/shop-types')
    shops=conn.execute("SELECT id,name,shop_type FROM shops ORDER BY name").fetchall()
    html="<h2>🏪 Shop Types</h2>"
    for s in shops:
        opts="".join("<option"+(" selected" if s['shop_type']==t else "")+">"+t+"</option>" for t in SHOP_TYPES)
        html+=("<form method='post' style='margin:10px 0'><b>"+str(s['name'])+"</b> "
               "<input type='hidden' name='shop_id' value='"+str(s['id'])+"'>"
               "<select name='shop_type'><option value=''>-- Select type --</option>"+opts+"</select> "
               "<button>Save</button></form>")
    html+="<p><a href='/superadmin'>Back</a></p>"
    return html
# ===== END SHOP TYPES =====

if __name__=="__main__":
    port=int(os.environ.get("PORT",5000))
    app.run(host="0.0.0.0", port=port, debug=(os.environ.get("PORT") is None))
