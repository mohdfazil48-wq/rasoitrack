import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, g, redirect, render_template_string, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.environ.get("RASOITRACK_SECRET") or "dev-secret-change-me"
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
SQLITE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rasoitrack.db")

CATEGORIES = ["Meal", "Breakfast", "Lunch", "Dinner", "Grocery", "Snacks", "Other"]

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None
    dict_row = None


def is_postgres() -> bool:
    return DATABASE_URL.startswith(("postgres://", "postgresql://")) and psycopg is not None


class DBAdapter:
    def __init__(self, conn, pg: bool):
        self.conn = conn
        self.pg = pg

    def _sql(self, query: str) -> str:
        return query.replace("?", "%s") if self.pg else query

    def execute(self, query: str, params=()):
        sql = self._sql(query)
        if self.pg:
            cur = self.conn.cursor(row_factory=dict_row)
            cur.execute(sql, params)
            return cur
        return self.conn.execute(sql, params)

    def commit(self):
        self.conn.commit()

    def close(self):
        self.conn.close()


def open_db_connection():
    if is_postgres():
        pg_url = DATABASE_URL
        if pg_url.startswith("postgres://"):
            pg_url = "postgresql://" + pg_url[len("postgres://"):]
        conn = psycopg.connect(pg_url)
        return DBAdapter(conn, True)

    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return DBAdapter(conn, False)


def get_db():
    if "db" not in g:
        g.db = open_db_connection()
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def ensure_entry_columns(db):
    if db.pg:
        db.execute("ALTER TABLE entries ADD COLUMN IF NOT EXISTS category TEXT DEFAULT 'Meal'")
        db.execute("ALTER TABLE entries ADD COLUMN IF NOT EXISTS quantity TEXT DEFAULT ''")
    else:
        cols = [r["name"] for r in db.execute("PRAGMA table_info(entries)").fetchall()]
        if "category" not in cols:
            db.execute("ALTER TABLE entries ADD COLUMN category TEXT DEFAULT 'Meal'")
        if "quantity" not in cols:
            db.execute("ALTER TABLE entries ADD COLUMN quantity TEXT DEFAULT ''")


def init_db():
    db = open_db_connection()
    if db.pg:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                pin_hash TEXT NOT NULL,
                recovery_code TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                category TEXT DEFAULT 'Meal',
                quantity TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                entry_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
    else:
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
                category TEXT DEFAULT 'Meal',
                quantity TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                entry_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
        """)
    ensure_entry_columns(db)
    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(**kwargs)
    return wrapped_view


def is_valid_pin(pin: str) -> bool:
    return pin.isdigit() and 4 <= len(pin) <= 6


BASE_STYLE = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RasoiTrack</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', Arial, sans-serif;
      background: #0f172a; color: #e2e8f0;
      min-height: 100vh; padding: 24px;
    }
    .container { max-width: 900px; margin: 0 auto; }
    .card {
      background: #1e293b; border: 1px solid #334155;
      border-radius: 12px; padding: 20px; margin-bottom: 18px;
    }
    .nav {
      display: flex; justify-content: space-between; align-items: center;
      margin-bottom: 18px; flex-wrap: wrap; gap: 10px;
    }
    .brand { font-size: 22px; font-weight: 800; color: #38bdf8; }
    .row { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin-bottom: 18px; }
    .stat { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 14px; }
    .stat-num { font-size: 22px; font-weight: 800; color: #38bdf8; }
    .stat-lbl { font-size: 12px; color: #94a3b8; margin-top: 2px; }
    input, select, textarea {
      width: 100%; background: #0f172a; color: #f8fafc;
      border: 1px solid #475569; border-radius: 8px; padding: 10px 12px; font-size: 14px;
    }
    input:focus, select:focus, textarea:focus { outline: none; border-color: #38bdf8; }
    button, .btn {
      background: #0284c7; color: #fff; border: none; border-radius: 8px;
      padding: 10px 16px; font-size: 14px; font-weight: 700; cursor: pointer;
      text-decoration: none; display: inline-block;
    }
    button:hover, .btn:hover { background: #0369a1; }
    .btn-sm { padding: 6px 12px; font-size: 12px; }
    .btn-secondary { background: #334155; }
    .btn-secondary:hover { background: #475569; }
    .btn-danger { background: #b91c1c; }
    .btn-danger:hover { background: #991b1b; }
    .msg {
      padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; font-weight: 600;
      background: rgba(56, 189, 248, 0.15); border: 1px solid #38bdf8; color: #bae6fd;
    }
    .err {
      padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; font-weight: 600;
      background: rgba(239, 68, 68, 0.15); border: 1px solid #ef4444; color: #fecaca;
    }
    .entry {
      background: #0f172a; border: 1px solid #334155; border-radius: 10px;
      padding: 14px; margin-bottom: 10px;
      display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap;
    }
    .meta { font-size: 12px; color: #94a3b8; margin-bottom: 4px; display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    .badge {
      background: #1e293b; border: 1px solid #475569; color: #7dd3fc;
      padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
    }
    .tabs { display: flex; gap: 12px; margin-bottom: 16px; }
    .tabs a { color: #94a3b8; text-decoration: none; font-weight: 700; }
    .tabs a.active { color: #38bdf8; }
    label { display: block; font-size: 13px; color: #cbd5e1; margin-bottom: 5px; font-weight: 600; }
    .field { margin-bottom: 12px; }
    .actions { display: flex; gap: 8px; align-items: center; }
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
  <div class="brand">RasoiTrack</div>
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
      <input type="text" name="username" required autocomplete="username" placeholder="e.g. ali or fatima" />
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
      <input type="text" name="username" required placeholder="Unique username" />
    </div>
    <div class="field">
      <label>Set 4–6 Digit PIN</label>
      <input type="password" name="pin" inputmode="numeric" maxlength="6" required placeholder="4 to 6 digits" />
    </div>
    <div class="field">
      <label>Confirm PIN</label>
      <input type="password" name="pin_confirm" inputmode="numeric" maxlength="6" required placeholder="Re-enter PIN" />
    </div>
    <div class="field">
      <label>Recovery Code (for PIN reset)</label>
      <input type="text" name="recovery_code" required placeholder="e.g. favourite dish or secret word" />
    </div>
    <button type="submit">Create User & PIN</button>
  </form>

  {% elif mode == 'reset' %}
  <form method="post">
    <div class="field">
      <label>Username</label>
      <input type="text" name="username" required placeholder="Existing username" />
    </div>
    <div class="field">
      <label>Recovery Code</label>
      <input type="text" name="recovery_code" required placeholder="Your saved recovery code" />
    </div>
    <div class="field">
      <label>New 4–6 Digit PIN</label>
      <input type="password" name="new_pin" inputmode="numeric" maxlength="6" required placeholder="New PIN" />
    </div>
    <div class="field">
      <label>Confirm New PIN</label>
      <input type="password" name="new_pin_confirm" inputmode="numeric" maxlength="6" required placeholder="Re-enter new PIN" />
    </div>
    <button type="submit">Update PIN (Keep Entries)</button>
  </form>
  {% endif %}
</div>
""")

DASH_TPL = BASE_STYLE.replace("{% block content %}{% endblock %}", """
<div class="nav">
  <div class="brand">RasoiTrack — {{ username }}</div>
  <div class="row" style="margin-bottom:0;">
    <a class="btn btn-secondary" href="{{ url_for('reset_pin') }}">Change / Reset PIN</a>
    <a class="btn btn-secondary" href="{{ url_for('logout') }}">Logout</a>
  </div>
</div>

{% if notice %}<div class="msg">{{ notice }}</div>{% endif %}
{% if error %}<div class="err">{{ error }}</div>{% endif %}

<div class="stats">
  <div class="stat">
    <div class="stat-num">{{ total_count }}</div>
    <div class="stat-lbl">Total Entries</div>
  </div>
  <div class="stat">
    <div class="stat-num">{{ today_count }}</div>
    <div class="stat-lbl">Today ({{ today }})</div>
  </div>
  <div class="stat">
    <div class="stat-num">{{ entries|length }}</div>
    <div class="stat-lbl">Showing Now</div>
  </div>
</div>

<div class="card">
  <h3 style="margin-bottom:12px;">{{ 'Edit Entry' if editing else 'Add Your Entry' }}</h3>
  <form method="post" action="{{ url_for('update_entry', entry_id=editing.id) if editing else url_for('add_entry') }}">
    <div class="row">
      <div style="flex:2; min-width:200px;">
        <label>Item / Dish / Entry Title</label>
        <input type="text" name="title" value="{{ editing.title if editing else '' }}" required placeholder="What did you prepare or log?" />
      </div>
      <div style="flex:1; min-width:140px;">
        <label>Category</label>
        <select name="category">
          {% set cur_cat = editing.category if editing and editing.category else 'Meal' %}
          {% for c in categories %}
            <option value="{{ c }}" {{ 'selected' if c == cur_cat else '' }}>{{ c }}</option>
          {% endfor %}
        </select>
      </div>
    </div>
    <div class="row">
      <div style="flex:1; min-width:150px;">
        <label>Quantity (optional)</label>
        <input type="text" name="quantity" value="{{ editing.quantity if editing and editing.quantity else '' }}" placeholder="e.g. 2 bowls, 1 kg, 4 rotis" />
      </div>
      <div style="flex:1; min-width:150px;">
        <label>Date</label>
        <input type="date" name="entry_date" value="{{ editing.entry_date if editing else today }}" required />
      </div>
    </div>
    <div class="field">
      <label>Notes (optional)</label>
      <textarea name="notes" rows="2" placeholder="Ingredients, recipe notes, or remarks...">{{ editing.notes if editing and editing.notes else '' }}</textarea>
    </div>
    <div class="actions">
      <button type="submit">{{ 'Save Changes' if editing else 'Save Entry' }}</button>
      {% if editing %}
        <a class="btn btn-secondary" href="{{ url_for('dashboard') }}">Cancel</a>
      {% endif %}
    </div>
  </form>
</div>

<div class="card">
  <h3 style="margin-bottom:12px;">Filter Your Entries</h3>
  <form method="get" action="{{ url_for('dashboard') }}">
    <div class="row">
      <div style="flex:1; min-width:140px;">
        <label>Category</label>
        <select name="category">
          <option value="">All Categories</option>
          {% for c in categories %}
            <option value="{{ c }}" {{ 'selected' if filter_category == c else '' }}>{{ c }}</option>
          {% endfor %}
        </select>
      </div>
      <div style="flex:1; min-width:150px;">
        <label>Date</label>
        <input type="date" name="date" value="{{ filter_date }}" />
      </div>
      <div style="flex:2; min-width:180px;">
        <label>Search</label>
        <input type="text" name="q" value="{{ filter_q }}" placeholder="Title, quantity, or notes..." />
      </div>
    </div>
    <div class="actions">
      <button type="submit" class="btn-sm">Apply Filter</button>
      <a class="btn btn-secondary btn-sm" href="{{ url_for('dashboard') }}">Reset</a>
    </div>
  </form>
</div>

<div class="card">
  <h3 style="margin-bottom:12px;">Your Entries ({{ entries|length }})</h3>
  {% if entries %}
    {% for e in entries %}
    <div class="entry">
      <div>
        <div class="meta">
          <span>{{ e.entry_date }}</span>
          <span class="badge">{{ e.category or 'Meal' }}</span>
          {% if e.quantity %}<span class="badge">Qty: {{ e.quantity }}</span>{% endif %}
        </div>
        <div style="font-size:16px; font-weight:700; margin-bottom:4px;">{{ e.title }}</div>
        {% if e.notes %}<div style="color:#cbd5e1; font-size:14px;">{{ e.notes }}</div>{% endif %}
      </div>
      <div class="actions">
        <a class="btn btn-secondary btn-sm" href="{{ url_for('edit_entry_form', entry_id=e.id) }}">Edit</a>
        <form method="post" action="{{ url_for('delete_entry', entry_id=e.id) }}">
          <button type="submit" class="btn-danger btn-sm">Delete</button>
        </form>
      </div>
    </div>
    {% endfor %}
  {% else %}
    <p style="color:#94a3b8;">Koi matching entry nahi mili. Filter clear karein ya nayi entry add karein.</p>
  {% endif %}
</div>
""")


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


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
        recovery_code = request.form.get("recovery_code", "").strip()

        if len(username) < 2:
            error = "Username kam se kam 2 characters ka hona chahiye."
        elif not is_valid_pin(pin):
            error = "PIN 4 se 6 digits ka hona chahiye."
        elif pin != pin_confirm:
            error = "Dono PIN match nahi kar rahe hain."
        elif not recovery_code:
            error = "Recovery code zaroori hai taaki PIN bhoolne par reset ho sake."
        else:
            db = get_db()
            existing = db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if existing:
                error = "Yeh username pehle se maujood hai."
            else:
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                db.execute(
                    "INSERT INTO users (username, pin_hash, recovery_code, created_at) VALUES (?, ?, ?, ?)",
                    (username, generate_password_hash(pin), generate_password_hash(recovery_code.lower()), now),
                )
                db.commit()
                session["notice"] = f"Account '{username}' ban gaya. Ab PIN se login karein."
                return redirect(url_for("login"))
    return render_template_string(AUTH_TPL, mode="register", error=error, notice=None)


@app.route("/reset-pin", methods=["GET", "POST"])
def reset_pin():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        recovery_code = request.form.get("recovery_code", "").strip().lower()
        new_pin = request.form.get("new_pin", "").strip()
        new_pin_confirm = request.form.get("new_pin_confirm", "").strip()

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not user or not check_password_hash(user["recovery_code"], recovery_code):
            error = "Username ya recovery code galat hai."
        elif not is_valid_pin(new_pin):
            error = "Naya PIN 4 se 6 digits ka hona chahiye."
        elif new_pin != new_pin_confirm:
            error = "Dono naye PIN match nahi kar rahe hain."
        else:
            db.execute("UPDATE users SET pin_hash = ? WHERE id = ?", (generate_password_hash(new_pin), user["id"]))
            db.commit()
            session.clear()
            session["notice"] = f"'{username}' ka PIN update ho gaya. Purani entries safe hain."
            return redirect(url_for("login"))
    return render_template_string(AUTH_TPL, mode="reset", error=error, notice=None)


def render_dashboard(editing=None):
    db = get_db()
    uid = session["user_id"]
    today = datetime.now().strftime("%Y-%m-%d")

    total_row = db.execute("SELECT COUNT(*) AS cnt FROM entries WHERE user_id = ?", (uid,)).fetchone()
    today_row = db.execute("SELECT COUNT(*) AS cnt FROM entries WHERE user_id = ? AND entry_date = ?", (uid, today)).fetchone()
    total_count = total_row["cnt"] if total_row else 0
    today_count = today_row["cnt"] if today_row else 0

    filter_category = request.args.get("category", "").strip()
    filter_date = request.args.get("date", "").strip()
    filter_q = request.args.get("q", "").strip()

    query = "SELECT id, title, category, quantity, notes, entry_date, created_at FROM entries WHERE user_id = ?"
    params = [uid]

    if filter_category in CATEGORIES:
        query += " AND category = ?"
        params.append(filter_category)
    else:
        filter_category = ""

    if filter_date:
        query += " AND entry_date = ?"
        params.append(filter_date)

    if filter_q:
        like = f"%{filter_q}%"
        query += " AND (title LIKE ? OR quantity LIKE ? OR notes LIKE ?)"
        params.extend([like, like, like])

    query += " ORDER BY entry_date DESC, id DESC"
    entries = db.execute(query, params).fetchall()

    notice = session.pop("notice", None)
    error = session.pop("error", None)
    return render_template_string(
        DASH_TPL,
        username=session["username"],
        entries=entries,
        editing=editing,
        categories=CATEGORIES,
        today=today,
        total_count=total_count,
        today_count=today_count,
        filter_category=filter_category,
        filter_date=filter_date,
        filter_q=filter_q,
        notice=notice,
        error=error,
    )


@app.route("/dashboard")
@login_required
def dashboard():
    return render_dashboard()


@app.route("/entries/<int:entry_id>/edit")
@login_required
def edit_entry_form(entry_id):
    db = get_db()
    entry = db.execute(
        "SELECT id, title, category, quantity, notes, entry_date FROM entries WHERE id = ? AND user_id = ?",
        (entry_id, session["user_id"]),
    ).fetchone()
    if not entry:
        session["error"] = "Entry nahi mili ya aapki nahi hai."
        return redirect(url_for("dashboard"))
    return render_dashboard(editing=entry)


@app.route("/entries/<int:entry_id>/update", methods=["POST"])
@login_required
def update_entry(entry_id):
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Meal").strip() or "Meal"
    quantity = request.form.get("quantity", "").strip()
    notes = request.form.get("notes", "").strip()
    entry_date = request.form.get("entry_date", "").strip() or datetime.now().strftime("%Y-%m-%d")

    if category not in CATEGORIES:
        category = "Other"

    if not title:
        session["error"] = "Entry title khali nahi ho sakta."
        return redirect(url_for("edit_entry_form", entry_id=entry_id))

    db = get_db()
    cur = db.execute(
        "UPDATE entries SET title = ?, category = ?, quantity = ?, notes = ?, entry_date = ? WHERE id = ? AND user_id = ?",
        (title, category, quantity, notes, entry_date, entry_id, session["user_id"]),
    )
    db.commit()
    if getattr(cur, "rowcount", 0) == 0:
        session["error"] = "Entry update nahi ho saki."
    else:
        session["notice"] = "Entry update ho gayi."
    return redirect(url_for("dashboard"))


@app.route("/entries/add", methods=["POST"])
@login_required
def add_entry():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Meal").strip() or "Meal"
    quantity = request.form.get("quantity", "").strip()
    notes = request.form.get("notes", "").strip()
    entry_date = request.form.get("entry_date", "").strip() or datetime.now().strftime("%Y-%m-%d")

    if category not in CATEGORIES:
        category = "Other"

    if not title:
        session["error"] = "Entry title khali nahi ho sakta."
    else:
        db = get_db()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.execute(
            "INSERT INTO entries (user_id, title, category, quantity, notes, entry_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (session["user_id"], title, category, quantity, notes, entry_date, now),
        )
        db.commit()
        session["notice"] = "Entry save ho gayi."
    return redirect(url_for("dashboard"))


@app.route("/entries/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete_entry(entry_id):
    db = get_db()
    db.execute("DELETE FROM entries WHERE id = ? AND user_id = ?", (entry_id, session["user_id"]))
    db.commit()
    session["notice"] = "Entry delete ho gayi."
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    session["notice"] = "Aap logout ho gaye hain."
    return redirect(url_for("login"))


try:
    init_db()
except Exception:
    pass

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
