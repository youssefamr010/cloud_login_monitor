
import os, time
from flask import Flask, request, render_template_string
import psycopg2

app = Flask(__name__)

def get_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        dbname=os.environ.get("DB_NAME", "loginmonitor"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", "postgres"),
    )

def init_db():
    conn = None
    for _ in range(20):
        try:
            conn = get_conn()
            break
        except Exception:
            time.sleep(2)
    if conn is None:
        raise RuntimeError("Database not reachable after 20 tries (check DB_HOST)")
    try:
        cur = conn.cursor()
        cur.execute("SELECT pg_advisory_xact_lock(42)")  # replicas start together: only one creates the table
        cur.execute("""CREATE TABLE IF NOT EXISTS attempts (
            id SERIAL PRIMARY KEY,
            username TEXT,
            success BOOLEAN,
            at TIMESTAMP DEFAULT NOW())""")
        conn.commit()
    finally:
        conn.close()

STYLE = """
<style>
:root{color-scheme:light;--bg:#eef1f7;--card:#fff;--ink:#141a2e;--mute:#5d6680;--line:#dde2ee;--acc:#3b4fe0;--bad:#d1344b;--ok:#0f8a6d}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#0f1424;--card:#181f34;--ink:#e8ebf5;--mute:#98a1bd;--line:#2a3350;--acc:#8c9bff;--bad:#ff6b7f;--ok:#3fd0a8}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "Segoe UI",system-ui,sans-serif}
main{max-width:920px;margin:auto;padding:32px 16px}
h1{margin:0;font-size:26px}h2{font-size:16px;margin:0 0 10px}a{color:var(--acc)}
header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:16px;overflow-x:auto}
.login{max-width:360px;margin:8vh auto}
input,button{font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}
.login input,.login button{width:100%;margin-top:10px}
button{cursor:pointer}button.main,button[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--bg)}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.msg{font-weight:600;color:var(--bad)}.msg.good{color:var(--ok)}
.stats{display:flex;gap:40px;flex-wrap:wrap}.stats b{display:block;font-size:30px;font-variant-numeric:tabular-nums}.stats span{color:var(--mute)}
.strip{display:flex;gap:3px;height:44px;align-items:flex-end;margin-top:16px}
.strip i{flex:1;max-width:14px;height:40%;border-radius:2px;background:var(--ok)}.strip i.bad{height:100%;background:var(--bad)}
ul{list-style:none;padding:0;margin:0;display:flex;gap:8px;flex-wrap:wrap}
li{border:1px solid var(--bad);color:var(--bad);border-radius:99px;padding:4px 14px;font-weight:600;overflow-wrap:anywhere}
li.none{border-color:var(--line);color:var(--mute);font-weight:400}
.tools{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}.tools input{flex:1;min-width:160px}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:8px;border-bottom:1px solid var(--line)}
.tag{font-weight:600;color:var(--ok)}.bad .tag{color:var(--bad)}
</style>
"""

HEAD = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Login monitor</title>' + STYLE

LOGIN = HEAD + """
<main class="login"><div class="card">
<h1>Login monitor</h1>
<form method="post">
  <input name="username" placeholder="Username" aria-label="Username" required autofocus>
  <input name="password" type="password" placeholder="Password" aria-label="Password">
  <button class="main">Log in</button>
</form>
<p class="msg {{ 'good' if ok }}" role="status">{{ msg }}</p>
<a href="/admin">Open the admin dashboard</a>
</div></main>
"""

ADMIN = HEAD + """
<main>
<header><h1>Login monitor</h1>
  <div><span id="state" role="status">Updates every 3 seconds</span> <button id="pause" aria-pressed="false">Pause</button> <a href="/">Back to login</a></div>
</header>
<section class="card" data-live="summary">
  <div class="stats">
    <div><b>{{ total }}</b><span>attempts</span></div>
    <div><b>{{ failed }}</b><span>failed</span></div>
    <div><b>{{ (100 * failed / total)|round|int if total else 0 }}%</b><span>failure rate</span></div>
    <div><b>{{ flagged|length }}</b><span>suspicious accounts</span></div>
  </div>
  <div class="strip" aria-label="Last 50 attempts, oldest to newest">{% for r in rows|reverse %}<i class="{{ '' if r[1] else 'bad' }}" title="{{ r[0] }}"></i>{% endfor %}</div>
</section>
<section class="card" data-live="flagged">
  <h2>Suspicious accounts (5 failures in a row)</h2>
  <ul>{% for u in flagged %}<li>{{ u }}</li>{% else %}<li class="none">none</li>{% endfor %}</ul>
</section>
<section class="card">
  <h2>All attempts (latest 50)</h2>
  <div class="tools">
    <input id="q" placeholder="Search by username" aria-label="Search by username">
    <button data-f="" aria-pressed="true">All</button><button data-f="bad" aria-pressed="false">Failed</button><button data-f="good" aria-pressed="false">Successful</button>
  </div>
  <table><thead><tr><th>Username</th><th>Result</th><th>Time (server)</th></tr></thead>
  <tbody data-live="rows">{% for r in rows %}<tr class="{{ 'good' if r[1] else 'bad' }}" data-u="{{ r[0]|lower }}"><td>{{ r[0] }}</td><td class="tag">{{ 'OK' if r[1] else 'FAILED' }}</td><td>{{ r[2].strftime('%Y-%m-%d %H:%M:%S') }}</td></tr>{% else %}<tr><td colspan="3">No attempts yet. Try logging in.</td></tr>{% endfor %}</tbody></table>
</section>
</main>
<script>
const $ = s => document.querySelector(s), all = s => document.querySelectorAll(s);
let filter = "", paused = false;
function apply() {
  const q = $("#q").value.toLowerCase();
  all("tr[data-u]").forEach(r => r.hidden = !(r.dataset.u.includes(q) && (!filter || r.className === filter)));
}
$("#q").oninput = apply;
all("[data-f]").forEach(b => b.onclick = () => {
  filter = b.dataset.f;
  all("[data-f]").forEach(x => x.setAttribute("aria-pressed", x === b));
  apply();
});
$("#pause").onclick = e => {
  paused = !paused;
  e.target.setAttribute("aria-pressed", paused);
  e.target.textContent = paused ? "Resume" : "Pause";
  $("#state").textContent = paused ? "Updates paused" : "Updates every 3 seconds";
};
async function refresh() {
  if (!paused) try {
    const res = await fetch("/admin", {cache: "no-store"});
    if (!res.ok) throw 0;
    const doc = new DOMParser().parseFromString(await res.text(), "text/html");
    if (!paused) {
      all("[data-live]").forEach(el => el.innerHTML = doc.querySelector(`[data-live="${el.dataset.live}"]`).innerHTML);
      apply();
      $("#state").textContent = "Updates every 3 seconds";
    }
  } catch { $("#state").textContent = "Connection lost, retrying"; }
  setTimeout(refresh, 3000);
}
setTimeout(refresh, 3000);
</script>
"""

@app.route("/", methods=["GET", "POST"])
def login():
    msg, ok = "", False
    if request.method == "POST":
        u = request.form["username"]
        p = request.form.get("password", "")
        ok = (u == "demo" and p == "demo123")
        conn = get_conn()
        try:
            cur = conn.cursor()
            cur.execute("INSERT INTO attempts (username, success) VALUES (%s, %s)", (u, ok))
            conn.commit()
        finally:
            conn.close()
        msg = "Welcome!" if ok else "Wrong username or password"
    return render_template_string(LOGIN, msg=msg, ok=ok)

@app.route("/admin")
def admin():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("""SELECT username FROM (
            SELECT username, success,
                   ROW_NUMBER() OVER (PARTITION BY username ORDER BY id DESC) rn
            FROM attempts) t
            WHERE rn <= 5
            GROUP BY username
            HAVING COUNT(*) = 5 AND BOOL_OR(success) = false""")
        flagged = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT username, success, at FROM attempts ORDER BY id DESC LIMIT 50")
        rows = cur.fetchall()
        cur.execute("SELECT COUNT(*), COUNT(*) FILTER (WHERE NOT success) FROM attempts")
        total, failed = cur.fetchall()[0]
    finally:
        conn.close()
    return render_template_string(ADMIN, flagged=flagged, rows=rows, total=total, failed=failed)

@app.route("/health")
def health():
    # Used by Kubernetes readiness probes and by the start-time measurement
    conn = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        return "ok", 200
    except Exception:
        return "database unreachable", 503
    finally:
        if conn is not None:
            conn.close()

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
