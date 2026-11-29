import os
import socket
import time
import pymysql
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)
DB = dict(
    host=os.getenv("DB_HOST", "172.18.255.200"),
    port=int(os.getenv("DB_PORT", "3306")),
    user=os.getenv("DB_USER", "user"),
    password=os.environ["DB_PASSWORD"],
    database=os.getenv("DB_NAME", "commerce"),
    autocommit=True,
    connect_timeout=3,
    read_timeout=5,
    cursorclass=pymysql.cursors.DictCursor,
)
POD = socket.gethostname()
DDL = """CREATE TABLE IF NOT EXISTS memo (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  content TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)"""
_ready = False


def conn():
    global _ready
    c = pymysql.connect(**DB)
    if not _ready:
        with c.cursor() as cur:
            cur.execute(DDL)
        _ready = True
    return c


PAGE = """<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>메모 게시판</title>
  <style>
    :root {
      --bg: #f4f6fb;
      --card: #ffffff;
      --text: #1e293b;
      --muted: #64748b;
      --primary: #2563eb;
      --primary-hover: #1d4ed8;
      --border: #e2e8f0;
      --badge-bg: #eff6ff;
      --badge-text: #1d4ed8;
      --danger: #dc2626;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 32px 16px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    .container {
      max-width: 720px;
      margin: 0 auto;
    }
    .header {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 20px;
    }
    h2 {
      margin: 0;
      font-size: 1.5rem;
      font-weight: 700;
    }
    .pod-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: var(--badge-bg);
      color: var(--badge-text);
      border: 1px solid #bfdbfe;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 600;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
      margin-bottom: 20px;
    }
    .memo-form {
      display: grid;
      grid-template-columns: 1fr 1.6fr auto;
      gap: 10px;
    }
    @media (max-width: 640px) {
      .memo-form { grid-template-columns: 1fr; }
    }
    input {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.95rem;
      color: var(--text);
      transition: border-color 0.15s, box-shadow 0.15s;
    }
    input:focus {
      outline: none;
      border-color: var(--primary);
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
    }
    button {
      padding: 10px 18px;
      border: none;
      border-radius: 8px;
      background: var(--primary);
      color: #fff;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s;
      white-space: nowrap;
    }
    button:hover:not(:disabled) { background: var(--primary-hover); }
    button:disabled { opacity: 0.6; cursor: not-allowed; }
    .status-msg {
      margin-top: 10px;
      font-size: 0.85rem;
      color: var(--danger);
      min-height: 1.2em;
    }
    .memo-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .memo-item {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 18px;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }
    .memo-top {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 4px;
    }
    .memo-title {
      font-weight: 700;
      font-size: 1rem;
    }
    .memo-id {
      color: var(--muted);
      font-size: 0.8rem;
      margin-right: 6px;
      font-weight: 600;
    }
    .memo-time {
      color: var(--muted);
      font-size: 0.78rem;
      white-space: nowrap;
    }
    .memo-content {
      margin: 0;
      color: #334155;
      font-size: 0.92rem;
      white-space: pre-wrap;
    }
    .empty {
      text-align: center;
      color: var(--muted);
      padding: 28px 12px;
      font-size: 0.92rem;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h2>메모 게시판</h2>
      <span class="pod-badge">Pod: {{pod}}</span>
    </div>

    <div class="card">
      <form class="memo-form" onsubmit="send(event)">
        <input id="t" placeholder="제목 (필수)" required>
        <input id="c" placeholder="내용 (선택)">
        <button id="btn" type="submit">저장</button>
      </form>
      <div id="err" class="status-msg"></div>
    </div>

    <ul id="l" class="memo-list"></ul>
  </div>

  <script>
    const listEl = document.getElementById('l');
    const titleEl = document.getElementById('t');
    const contentEl = document.getElementById('c');
    const btnEl = document.getElementById('btn');
    const errEl = document.getElementById('err');

    function escapeHtml(str) {
      return String(str ?? '').replace(/[&<>"']/g, ch => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
      }[ch]));
    }

    async function load() {
      errEl.textContent = '';
      try {
        const r = await fetch('/api/memos');
        if (!r.ok) throw new Error('메모 목록을 불러오지 못했습니다.');
        const j = await r.json();
        if (!j.length) {
          listEl.innerHTML = '<li class="card empty">아직 등록된 메모가 없습니다. 첫 메모를 남겨보세요!</li>';
          return;
        }
        listEl.innerHTML = j.map(m => `
          <li class="memo-item">
            <div class="memo-top">
              <div>
                <span class="memo-id">#${escapeHtml(m.id)}</span>
                <span class="memo-title">${escapeHtml(m.title)}</span>
              </div>
              <span class="memo-time">${escapeHtml(m.created_at || '')}</span>
            </div>
            ${m.content ? `<p class="memo-content">${escapeHtml(m.content)}</p>` : ''}
          </li>
        `).join('');
      } catch (e) {
        errEl.textContent = e.message || '조회 중 오류가 발생했습니다.';
      }
    }

    async function send(e) {
      e.preventDefault();
      errEl.textContent = '';
      const title = titleEl.value.trim();
      const content = contentEl.value.trim();
      if (!title) return;

      btnEl.disabled = true;
      try {
        const r = await fetch('/api/memos', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ title, content })
        });
        if (!r.ok) throw new Error('메모 저장에 실패했습니다.');
        titleEl.value = '';
        contentEl.value = '';
        await load();
      } catch (err) {
        errEl.textContent = err.message || '저장 중 오류가 발생했습니다.';
      } finally {
        btnEl.disabled = false;
        titleEl.focus();
      }
    }

    load();
  </script>
</body>
</html>"""


@app.get("/")
def index():
    return render_template_string(PAGE, pod=POD)


@app.get("/healthz")
def healthz():
    return "ok"


@app.get("/api/whoami")
def whoami():
    return jsonify(pod=POD)


@app.get("/api/memos")
def list_memos():
    c = conn()
    with c, c.cursor() as cur:
        cur.execute("SELECT id,title,content,created_at FROM memo ORDER BY id DESC LIMIT 50")
        rows = cur.fetchall()
    for r in rows:
        r["created_at"] = str(r["created_at"])
    return jsonify(rows)


@app.post("/api/memos")
def add_memo():
    d = request.get_json(force=True)
    c = conn()
    with c, c.cursor() as cur:
        cur.execute("INSERT INTO memo(title,content) VALUES (%s,%s)", (d["title"], d.get("content", "")))
        new_id = cur.lastrowid
    return jsonify(id=new_id, pod=POD), 201


@app.get("/api/slow")
def slow():
    time.sleep(float(request.args.get("ms", "300")) / 1000)
    return jsonify(pod=POD)