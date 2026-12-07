import json, base64, urllib.request, urllib.error
import re
import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, g, redirect, render_template_string, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "rasoitrack-shia-kitchen-secret-2026")
DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "rasoitrack.db"))

CATEGORIES = [
    "Oil & Ghee",
    "Atta & Rice",
    "Dal & Pulses",
    "Sugar, Tea & Salt",
    "Spices & Masale",
    "Dry Fruits & Niyaz Specials",
    "Dairy & Fresh",
    "Other",
]

DEFAULT_SHIA_KITCHEN_ITEMS = [
    # Oil & Ghee
    ("Mustard Oil (Sarson ka Tel)", "Oil & Ghee", "Nahi", "0 L"),
    ("Refined / Sunflower Cooking Oil", "Oil & Ghee", "Nahi", "0 L"),
    ("Desi Ghee", "Oil & Ghee", "Nahi", "0 L"),
    ("Olive Oil", "Oil & Ghee", "Nahi", "0 L"),
    # Atta & Rice
    ("Wheat Flour (Chakki Atta)", "Atta & Rice", "Nahi", "0 gm"),
    ("Basmati Rice (Biryani / Pulao)", "Atta & Rice", "Nahi", "0 gm"),
    ("Daily Steam / Sella Rice", "Atta & Rice", "Nahi", "0 gm"),
    ("Besan (Gram Flour)", "Atta & Rice", "Nahi", "0 gm"),
    ("Sooji / Rava", "Atta & Rice", "Nahi", "0 gm"),
    ("Maida", "Atta & Rice", "Nahi", "0 gm"),
    ("Poha / Daliya", "Atta & Rice", "Nahi", "0 gm"),
    # Dal & Pulses
    ("Arhar / Toor Dal", "Dal & Pulses", "Nahi", "0 gm"),
    ("Chana Dal", "Dal & Pulses", "Nahi", "0 gm"),
    ("Masoor Dal (Red/Black)", "Dal & Pulses", "Nahi", "0 gm"),
    ("Moong Dal", "Dal & Pulses", "Nahi", "0 gm"),
    ("Kabuli Chana (Safed Chana)", "Dal & Pulses", "Nahi", "0 gm"),
    ("Kala Chana", "Dal & Pulses", "Nahi", "0 gm"),
    ("Rajma", "Dal & Pulses", "Nahi", "0 gm"),
    # Sugar, Tea & Salt
    ("Sugar (Cheeni)", "Sugar, Tea & Salt", "Nahi", "0 gm"),
    ("Jaggery (Gur)", "Sugar, Tea & Salt", "Nahi", "0 gm"),
    ("Iodized Salt (Namak)", "Sugar, Tea & Salt", "Nahi", "0 gm"),
    ("Sendha / Kala Namak", "Sugar, Tea & Salt", "Nahi", "0 gm"),
    ("Tea Leaves (Chai Patti)", "Sugar, Tea & Salt", "Nahi", "0 gm"),
    ("Coffee", "Sugar, Tea & Salt", "Nahi", "0 gm"),
    # Spices & Masale
    ("Haldi (Turmeric Powder)", "Spices & Masale", "Nahi", "0 gm"),
    ("Lal Mirch (Red Chilli Powder)", "Spices & Masale", "Nahi", "0 gm"),
    ("Dhaniya (Coriander Powder)", "Spices & Masale", "Nahi", "0 gm"),
    ("Garam Masala", "Spices & Masale", "Nahi", "0 gm"),
    ("Jeera (Cumin Seeds)", "Spices & Masale", "Nahi", "0 gm"),
    ("Kali Mirch (Black Pepper)", "Spices & Masale", "Nahi", "0 gm"),
    ("Chhoti Elaichi & Laung (Cardamom/Cloves)", "Spices & Masale", "Nahi", "0 gm"),
    ("Badi Elaichi & Dalchini (Cinnamon)", "Spices & Masale", "Nahi", "0 gm"),
    ("Ginger-Garlic Paste", "Spices & Masale", "Nahi", "0 gm"),
    ("Biryani / Pulao Masala", "Spices & Masale", "Nahi", "0 gm"),
    ("Nihari / Haleem / Korma Masala", "Spices & Masale", "Nahi", "0 gm"),
    # Dry Fruits & Niyaz Specials
    ("Khajoor (Dates - Ajwa / Kimia)", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    ("Badam (Almonds)", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    ("Kaju (Cashews)", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    ("Kishmish (Raisins)", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    ("Makhana (Fox Nuts)", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    ("Seviyan (Vermicelli - Sheer Khurma/Zarda)", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    ("Rooh Afza / Sharbat", "Dry Fruits & Niyaz Specials", "Nahi", "0 L"),
    ("Kewra Water", "Dry Fruits & Niyaz Specials", "Nahi", "0 L"),
    ("Gulab Jal (Rose Water)", "Dry Fruits & Niyaz Specials", "Nahi", "0 L"),
    ("Zafran (Saffron)", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    ("Sabudana", "Dry Fruits & Niyaz Specials", "Nahi", "0 gm"),
    # Dairy & Fresh
    ("Milk / Dahi", "Dairy & Fresh", "Nahi", "0 L"),
    ("Onions (Pyaz) & Potatoes (Aloo)", "Dairy & Fresh", "Nahi", "0 gm"),
    ("Tomatoes, Ginger & Green Chillies", "Dairy & Fresh", "Nahi", "0 gm"),
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db()
    with app.app_context():
        restore_from_github():
    db = sqlite3.connect(DB_PATH)
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            pin_hash TEXT NOT NULL,
            recovery_code TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT DEFAULT 'Oil & Ghee',
            status TEXT DEFAULT 'Hai',
            quantity TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            entry_date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    """)
    cols = [r[1] for r in db.execute("PRAGMA table_info(entries)").fetchall()]
    if "status" not in cols:
        db.execute("ALTER TABLE entries ADD COLUMN status TEXT DEFAULT 'Hai'")
    db.commit()
    sync_to_github()
    db.close()


def seed_default_items(user_id):
    db = get_db()
    existing = {
        r["title"].strip().lower()
        for r in db.execute("SELECT title FROM entries WHERE user_id = ?", (user_id,)).fetchall()
    }
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    today = datetime.now().strftime("%Y-%m-%d")
    added = 0
    for title, cat, status, qty in DEFAULT_SHIA_KITCHEN_ITEMS:
        if title.lower() not in existing:
            db.execute(
                "INSERT INTO entries (user_id, title, category, status, quantity, notes, entry_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, title, cat, status, qty, "", today, now),
            )
            added += 1
    db.commit()
    sync_to_github()
    return added


def is_valid_pin(pin):
    return pin.isdigit() and 4 <= len(pin) <= 6


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


BASE_STYLE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RasoiTrack — Muslim / Shia Kitchen Inventory</title>
  <style>
    * { box-sizing: border-box; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
    body { margin: 0; background: #0f172a; color: #f8fafc; padding-bottom: 40px; }
    .container { max-width: 820px; margin: 0 auto; padding: 14px; }
    .nav { display: flex; justify-content: space-between; align-items: center; padding: 12px 0; border-bottom: 1px solid #1e293b; margin-bottom: 14px; flex-wrap: wrap; gap: 8px; }
    .brand { font-size: 20px; font-weight: 800; color: #34d399; }
    .sub-brand { font-size: 12px; color: #94a3b8; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 14px; padding: 16px; margin-bottom: 14px; }
    .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 14px; }
    .stat { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 10px; text-align: center; }
    .stat-num { font-size: 22px; font-weight: 800; }
    .stat-lbl { font-size: 12px; color: #94a3b8; font-weight: 600; }
    .row { display: flex; gap: 10px; flex-wrap: wrap; }
    label { display: block; font-size: 12px; color: #cbd5e1; margin-bottom: 4px; font-weight: 700; }
    input, select {
      width: 100%; padding: 10px 12px; border-radius: 9px; border: 1px solid #475569;
      background: #0f172a; color: #f8fafc; font-size: 14px;
    }
    input:focus, select:focus { outline: none; border-color: #34d399; }
    button, .btn {
      padding: 10px 14px; border: none; border-radius: 9px; font-weight: 700; font-size: 13px;
      cursor: pointer; background: #10b981; color: #064e3b; text-decoration: none; display: inline-block;
    }
    .btn-secondary { background: #334155; color: #f8fafc; }
    .btn-danger { background: #ef4444; color: #fff; }
    .btn-sm { padding: 6px 10px; font-size: 12px; }
    .btn-hai { background: #059669; color: #fff; }
    .btn-nahi { background: #dc2626; color: #fff; }
    .btn-muted { background: #0f172a; color: #94a3b8; border: 1px solid #475569; }
    .err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 12px; font-size: 13px; }
    .msg { background: #064e3b; color: #a7f3d0; padding: 10px; border-radius: 8px; margin-bottom: 12px; font-size: 13px; }
    .tabs { display: flex; gap: 14px; margin-bottom: 16px; }
    .tabs a { color: #94a3b8; text-decoration: none; font-weight: 700; }
    .tabs a.active { color: #34d399; }
    .field { margin-bottom: 12px; }
    .item-card {
      background: #0f172a; border: 1px solid #334155; border-radius: 12px; padding: 12px;
      margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
    }
    .item-card.out { border-left: 4px solid #ef4444; }
    .item-card.in { border-left: 4px solid #10b981; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; background: #334155; color: #e2e8f0; }
    .badge-hai { background: #064e3b; color: #6ee7b7; }
    .badge-nahi { background: #7f1d1d; color: #fca5a5; }
    .inline-form { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .qty-input { width: 110px !important; padding: 6px 8px !important; font-size: 13px !important; }
  </style>
</head>
<body>
  <div class="container">
    {% block content %}{% endblock %}
  </div>
</body>
</html>
"""

AUTH_TPL = BASE_STYLE.replace("{% block content %}{% endblock %}", """
<div class="nav">
  <div>
    <div class="brand">🕌 RasoiTrack Kitchen</div>
    <div class="sub-brand">Muslim / Shia Household Rashan & Niyaz Inventory</div>
  </div>
</div>
<div class="card">
  <div class="tabs">
    <a href="{{ url_for('login') }}" class="{{ 'active' if mode == 'login' else '' }}">Login</a>
    <a href="{{ url_for('register') }}" class="{{ 'active' if mode == 'register' else '' }}">New User Setup</a>
    <a href="{{ url_for('reset_pin') }}" class="{{ 'active' if mode == 'reset' else '' }}">Reset PIN</a>
  </div>

  {% if error %}<div class="err">{{ error }}</div>{% endif %}
  {% if notice %}<div class="msg">{{ notice }}</div>{% endif %}

  {% if mode == 'login' %}
  <form method="post">
    <div class="field">
      <label>Username</label>
      <input type="text" name="username" required autocomplete="username" placeholder="e.g. fazil" />
    </div>
    <div class="field">
      <label>4–6 Digit PIN</label>
      <input type="password" name="pin" inputmode="numeric" maxlength="6" required placeholder="Enter PIN" />
    </div>
    <button type="submit">Login</button>
  </form>

  {% elif mode == 'register' %}
  <form method="post">
    <div class="field">
      <label>Choose Username</label>
      <input type="text" name="username" required placeholder="e.g. fazil" />
    </div>
    <div class="field">
      <label>Create 4–6 Digit PIN</label>
      <input type="password" name="pin" inputmode="numeric" maxlength="6" required placeholder="e.g. 1234" />
    </div>
    <div class="field">
      <label>Confirm PIN</label>
      <input type="password" name="pin_confirm" inputmode="numeric" maxlength="6" required placeholder="Re-enter PIN" />
    </div>
    <div class="field">
      <label>Recovery Word (PIN bhoolne par kaam aayega)</label>
      <input type="text" name="recovery_code" required placeholder="e.g. karbala or lucknow" />
    </div>
    <button type="submit">Create Account + Load Kitchen Items</button>
  </form>

  {% elif mode == 'reset' %}
  <form method="post">
    <div class="field">
      <label>Username</label>
      <input type="text" name="username" required />
    </div>
    <div class="field">
      <label>Recovery Word</label>
      <input type="text" name="recovery_code" required />
    </div>
    <div class="field">
      <label>New 4–6 Digit PIN</label>
      <input type="password" name="new_pin" inputmode="numeric" maxlength="6" required />
    </div>
    <button type="submit">Reset PIN</button>
  </form>
  {% endif %}
</div>
""")

DASH_TPL = BASE_STYLE.replace("{% block content %}{% endblock %}", """
<div class="nav">
  <div>
    <div class="brand">🕌 RasoiTrack — {{ username }}</div>
    <div class="sub-brand">Muslim / Shia Kitchen Samaan (Hai / Nahi & Quantity)</div>
  </div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;">
    <form method="post" action="{{ url_for('load_defaults') }}" style="margin:0;">
      <button type="submit" class="btn-secondary btn-sm">📥 Load Default Items</button>
    </form>
    <a class="btn btn-secondary btn-sm" href="{{ url_for('logout') }}">Logout</a>
  </div>
</div>

{% if error %}<div class="err">{{ error }}</div>{% endif %}
{% if notice %}<div class="msg">{{ notice }}</div>{% endif %}

<div class="stats">
  <div class="stat"><div class="stat-num" style="color:#38bdf8;">{{ total_count }}</div><div class="stat-lbl">Total Items</div></div>
  <div class="stat"><div class="stat-num" style="color:#34d399;">{{ hai_count }}</div><div class="stat-lbl">Hai ✅ (In Stock)</div></div>
  <div class="stat"><div class="stat-num" style="color:#f87171;">{{ nahi_count }}</div><div class="stat-lbl">Nahi ❌ (Khatam)</div></div>
</div>

<!-- ADD NEW CUSTOM ITEM -->
<div class="card">
  <h3 style="margin:0 0 10px 0; font-size:15px;">➕ Naya Samaan Add Karein</h3>
  <form method="post" action="{{ url_for('add_entry') }}">
    <div class="row">
      <div style="flex:2; min-width:170px;">
        <label>Item Name *</label>
        <input type="text" name="title" required placeholder="e.g. Khoya, Paneer, Matar..." />
      </div>
      <div style="flex:1.4; min-width:150px;">
        <label>Category</label>
        <select name="category">
          {% for c in categories %}
            <option value="{{ c }}">{{ c }}</option>
          {% endfor %}
        </select>
      </div>
      <div style="flex:1; min-width:110px;">
        <label>Status</label>
        <select name="status">
          <option value="Hai">Hai ✅</option>
          <option value="Nahi">Nahi ❌</option>
        </select>
      </div>
      <div style="flex:1.2; min-width:120px;">
        <label>Quantity</label>
        <input type="text" name="quantity" placeholder="e.g. 2 Kg / 1 Ltr" />
      </div>
    </div>
    <div style="margin-top:10px;">
      <button type="submit">Add Item</button>
    </div>
  </form>
</div>

<!-- FILTER -->
<div class="card">
  <form method="get" action="{{ url_for('dashboard') }}">
    <div class="row">
      <div style="flex:1.2; min-width:130px;">
        <label>Status Filter</label>
        <select name="status">
          <option value="">All (Hai + Nahi)</option>
          <option value="Hai" {{ 'selected' if filter_status == 'Hai' else '' }}>Hai ✅ (Available)</option>
          <option value="Nahi" {{ 'selected' if filter_status == 'Nahi' else '' }}>Nahi ❌ (Shopping List)</option>
        </select>
      </div>
      <div style="flex:1.4; min-width:150px;">
        <label>Category</label>
        <select name="category">
          <option value="">All Categories</option>
          {% for c in categories %}
            <option value="{{ c }}" {{ 'selected' if filter_category == c else '' }}>{{ c }}</option>
          {% endfor %}
        </select>
      </div>
      <div style="flex:2; min-width:170px;">
        <label>Search Samaan</label>
        <input type="text" name="q" value="{{ filter_q }}" placeholder="Oil, Sugar, Khajoor, Dal..." />
      </div>
    </div>
    <div style="margin-top:10px; display:flex; gap:8px;">
      <button type="submit" class="btn-sm">Filter</button>
      <a class="btn btn-secondary btn-sm" href="{{ url_for('dashboard') }}">Reset</a>
      <a class="btn btn-danger btn-sm" href="{{ url_for('dashboard', status='Nahi') }}">🛒 Sirf Nahi ❌ (Bazar List)</a>
    </div>
  </form>
</div>

<!-- ITEMS LIST WITH INLINE HAI / NAHI & QUANTITY UPDATE -->
<div class="card">
  <h3 style="margin:0 0 12px 0; font-size:16px;">Kitchen Samaan List ({{ entries|length }})</h3>
  {% for e in entries %}
  <div class="item-card {{ 'out' if e.status == 'Nahi' else 'in' }}">
    <div style="flex:1; min-width:210px;">
      <div style="margin-bottom:4px;">
        <span class="badge">{{ e.category }}</span>
        {% if e.status == 'Nahi' %}
          <span class="badge badge-nahi">Nahi ❌</span>
        {% else %}
          <span class="badge badge-hai">Hai ✅</span>
        {% endif %}
      </div>
      <div style="font-size:15px; font-weight:700;">{{ e.title }}</div>
      <div style="font-size:12px; color:#94a3b8; margin-top:2px;">
        Current Qty: <b style="color:#e2e8f0;">{{ e.quantity or 'Not set' }}</b> • Updated: {{ e.entry_date }}
      </div>
    </div>

    <div class="inline-form">
      <form method="post" action="{{ url_for('quick_update', entry_id=e.id) }}" class="inline-form">
        <input type="text" name="quantity" value="{{ e.quantity or '' }}" placeholder="Qty (e.g. 2 Kg)" class="qty-input" />
        <button type="submit" name="status" value="Hai" class="btn-sm {{ 'btn-hai' if e.status == 'Hai' else 'btn-muted' }}">Hai ✅</button>
        <button type="submit" name="status" value="Nahi" class="btn-sm {{ 'btn-nahi' if e.status == 'Nahi' else 'btn-muted' }}">Nahi ❌</button>
      </form>
      <form method="post" action="{{ url_for('delete_entry', entry_id=e.id) }}" onsubmit="return confirm('Delete item?');">
        <button type="submit" class="btn-secondary btn-sm">🗑️</button>
      </form>
    </div>
  </div>
  {% else %}
  <p style="color:#94a3b8;">Koi item nahi mila. Upar <b>📥 Load Default Items</b> dabayein.</p>
  {% endfor %}
</div>
""")


@app.route("/")
def index():
    return redirect(url_for("dashboard") if "user_id" in session else url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    notice = session.pop("notice", None)
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        pin = request.form.get("pin", "").strip()
        user = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["pin_hash"], pin):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        error = "Invalid username ya PIN."
    return render_template_string(AUTH_TPL, mode="login", error=error, notice=notice)


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        pin = request.form.get("pin", "").strip()
        pin_confirm = request.form.get("pin_confirm", "").strip()
        recovery_code = request.form.get("recovery_code", "").strip().lower()

        if len(username) < 2:
            error = "Username kam se kam 2 characters ka hona chahiye."
        elif not is_valid_pin(pin):
            error = "PIN 4 se 6 digits ka number hona chahiye."
        elif pin != pin_confirm:
            error = "Dono PIN match nahi kar rahe."
        elif not recovery_code:
            error = "Recovery word zaroori hai."
        else:
            db = get_db()
            if db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
                error = "Yeh username pehle se bana hua hai."
            else:
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cur = db.execute(
                    "INSERT INTO users (username, pin_hash, recovery_code, created_at) VALUES (?, ?, ?, ?)",
                    (username, generate_password_hash(pin), recovery_code, now),
                )
                db.commit()
                sync_to_github()
                user_id = cur.lastrowid
                seed_default_items(user_id)
                session.clear()
                session["user_id"] = user_id
                session["username"] = username
                session["notice"] = "Account ban gaya aur Muslim/Shia Kitchen ke 49 zaroori items load ho gaye!"
                return redirect(url_for("dashboard"))
    return render_template_string(AUTH_TPL, mode="register", error=error, notice=None)


@app.route("/reset-pin", methods=["GET", "POST"])
def reset_pin():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        recovery_code = request.form.get("recovery_code", "").strip().lower()
        new_pin = request.form.get("new_pin", "").strip()
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not user or user["recovery_code"].strip().lower() != recovery_code:
            error = "Username ya Recovery Word galat hai."
        elif not is_valid_pin(new_pin):
            error = "New PIN 4 se 6 digits ka hona chahiye."
        else:
            db.execute("UPDATE users SET pin_hash = ? WHERE id = ?", (generate_password_hash(new_pin), user["id"]))
            db.commit()
            sync_to_github()
            session["notice"] = "PIN reset ho gaya! Ab login karein."
            return redirect(url_for("login"))
    return render_template_string(AUTH_TPL, mode="reset", error=error, notice=None)


@app.route("/dashboard")
@login_required
def sync_user_units(user_id):
    db = get_db()
    rows = db.execute("SELECT id, title, category, status, quantity FROM entries WHERE user_id = ?", (user_id,)).fetchall()
    changed = False
    for r in rows:
        is_liq = is_liquid_item(r["title"], r["category"])
        raw_q = (r["quantity"] or "").strip()
        num = parse_qty_number(raw_q)
        target_unit = "L" if is_liq else "gm"
        # If quantity has no unit or wrong unit (e.g. '0', '1', '1 kg', etc.), normalize to L or gm
        if not raw_q.endswith(f" {target_unit}"):
            if r["status"] == "Nahi" or num <= 0:
                new_q = f"0 {target_unit}"
                new_status = "Nahi"
            else:
                new_q = format_qty(num, is_liq)
                new_status = "Hai"
            db.execute(
                "UPDATE entries SET quantity = ?, status = ? WHERE id = ?",
                (new_q, new_status, r["id"]),
            )
            changed = True
    if changed:
        db.commit()
        sync_to_github()

def dashboard():
    sync_user_units(session["user_id"])
    db = get_db()
    uid = session["user_id"]

    # Auto-seed if user has 0 items
    cnt = db.execute("SELECT COUNT(*) AS c FROM entries WHERE user_id = ?", (uid,)).fetchone()["c"]
    if cnt == 0:
        seed_default_items(uid)

    filter_status = request.args.get("status", "").strip()
    filter_category = request.args.get("category", "").strip()
    filter_q = request.args.get("q", "").strip()

    query = "SELECT * FROM entries WHERE user_id = ?"
    params = [uid]
    if filter_status:
        query += " AND status = ?"
        params.append(filter_status)
    if filter_category:
        query += " AND category = ?"
        params.append(filter_category)
    if filter_q:
        query += " AND (LOWER(title) LIKE ? OR LOWER(quantity) LIKE ? OR LOWER(category) LIKE ?)"
        like_q = f"%{filter_q.lower()}%"
        params.extend([like_q, like_q, like_q])
    query += " ORDER BY CASE WHEN status = 'Nahi' THEN 0 ELSE 1 END, category ASC, title ASC"

    entries = db.execute(query, params).fetchall()
    all_rows = db.execute("SELECT status FROM entries WHERE user_id = ?", (uid,)).fetchall()
    total_count = len(all_rows)
    hai_count = sum(1 for r in all_rows if r["status"] != "Nahi")
    nahi_count = sum(1 for r in all_rows if r["status"] == "Nahi")

    return render_template_string(
        DASH_TPL,
        username=session.get("username", "User"),
        categories=CATEGORIES,
        entries=entries,
        total_count=total_count,
        hai_count=hai_count,
        nahi_count=nahi_count,
        filter_status=filter_status,
        filter_category=filter_category,
        filter_q=filter_q,
        error=session.pop("error", None),
        notice=session.pop("notice", None),
    )


@app.route("/load-defaults", methods=["POST"])
@login_required
def load_defaults():
    added = seed_default_items(session["user_id"])
    session["notice"] = f"{added} naye standard Muslim/Shia kitchen items add ho gaye."
    return redirect(url_for("dashboard"))


@app.route("/entries/add", methods=["POST"])
@login_required
def add_entry():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Oil & Ghee").strip()
    status = request.form.get("status", "Hai").strip()
    quantity = request.form.get("quantity", "").strip()
    if not title:
        session["error"] = "Item name khali nahi ho sakta."
    else:
        db = get_db()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today = datetime.now().strftime("%Y-%m-%d")
        db.execute(
            "INSERT INTO entries (user_id, title, category, status, quantity, notes, entry_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (session["user_id"], title, category, status, quantity, "", today, now),
        )
        db.commit()
        sync_to_github()
        session["notice"] = f"'{title}' ({status}) add ho gaya."
    return redirect(url_for("dashboard"))


LIQUID_KEYWORDS = (
    "oil", "tel", "ghee", "milk", "doodh", "vinegar", "sirka",
    "rooh afza", "sharbat", "kewra", "gulab", "rose water",
    "honey", "shahad", "sauce", "juice", "water", "cream", "curd", "dahi"
)

def is_liquid_item(title, category=""):
    text = f"{title} {category}".lower()
    return any(k in text for k in LIQUID_KEYWORDS)

def format_qty(num, is_liq):
    if num <= 0:
        return "0 L" if is_liq else "0 gm"
    if is_liq:
        val = f"{num:.2f}".rstrip("0").rstrip(".")
        return f"{val} L"
    return f"{int(round(num))} gm"

def parse_qty_number(qty_str):
    if not qty_str:
        return 0.0
    m = re.search(r"(\d+(?:\.\d+)?)", str(qty_str))
    return float(m.group(1)) if m else 0.0

@app.route("/entries/<int:entry_id>/quick", methods=["POST"])
@login_required
def quick_update(entry_id):
    db = get_db()
    row = db.execute(
        "SELECT title, category, status, quantity FROM entries WHERE id = ? AND user_id = ?",
        (entry_id, session["user_id"]),
    ).fetchone()
    if not row:
        return redirect(url_for("dashboard"))

    is_liq = is_liquid_item(row["title"], row["category"])
    step_delta = request.form.get("delta", "").strip()
    raw_qty = request.form.get("quantity", "").strip()
    status = request.form.get("status", row["status"] or "Nahi").strip()

    if step_delta in ("inc", "dec"):
        cur_num = parse_qty_number(row["quantity"])
        inc_val = 0.5 if is_liq else 100.0
        new_num = cur_num + inc_val if step_delta == "inc" else max(0.0, cur_num - inc_val)
        status = "Hai" if new_num > 0 else "Nahi"
        quantity = format_qty(new_num, is_liq)
    else:
        if raw_qty:
            num = parse_qty_number(raw_qty)
            if status == "Hai" and num <= 0:
                num = 1.0 if is_liq else 100.0
            elif status == "Nahi":
                num = 0.0
            quantity = format_qty(num, is_liq)
        else:
            if status == "Hai":
                cur_num = parse_qty_number(row["quantity"])
                num = cur_num if cur_num > 0 else (1.0 if is_liq else 100.0)
                quantity = format_qty(num, is_liq)
            else:
                quantity = format_qty(0.0, is_liq)

    today = datetime.now().strftime("%Y-%m-%d")
    db.execute(
        "UPDATE entries SET status = ?, quantity = ?, entry_date = ? WHERE id = ? AND user_id = ?",
        (status, quantity, today, entry_id, session["user_id"]),
    )
    db.commit()
    sync_to_github()
    session["notice"] = f"{row['title']}: {status} ({quantity})"
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/entries/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete_entry(entry_id):
    db = get_db()
    db.execute("DELETE FROM entries WHERE id = ? AND user_id = ?", (entry_id, session["user_id"]))
    db.commit()
    sync_to_github()
    session["notice"] = "Item delete ho gaya."
    return redirect(url_for("dashboard"))


@app.route("/entries/reset-all", methods=["POST"])
@login_required
def reset_all_entries():
    db = get_db()
    today = datetime.now().strftime("%Y-%m-%d")
    rows = db.execute("SELECT id, title, category FROM entries WHERE user_id = ?", (session["user_id"],)).fetchall()
    for r in rows:
        q = "0 L" if is_liquid_item(r["title"], r["category"]) else "0 gm"
        db.execute(
            "UPDATE entries SET status = 'Nahi', quantity = ?, entry_date = ? WHERE id = ?",
            (q, today, r["id"]),
        )
    db.commit()
    sync_to_github()
    session["notice"] = "Sab items ko 'Nahi ❌' (0 gm / 0 L) par reset kar diya gaya hai."
    return redirect(url_for("dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    session["notice"] = "Aap logout ho gaye hain."
    return redirect(url_for("login"))


try:
    init_db()
    with app.app_context():
        restore_from_github()
except Exception:
    pass

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)