import os, socket, time
import pymysql
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)
DB = dict(
    host=os.getenv("DB_HOST", "172.18.255.200"),
    port=int(os.getenv("DB_PORT", "3306")),
    user=os.getenv("DB_USER", "user"),
    password=os.environ["DB_PASSWORD"],
    database=os.getenv("DB_NAME", "commerce"),
    autocommit=True, connect_timeout=3, read_timeout=5,
    cursorclass=pymysql.cursors.DictCursor,
)
POD = socket.gethostname()
DDL = """CREATE TABLE IF NOT EXISTS memo (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  content TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""
_ready = False

def conn():
    global _ready
    c = pymysql.connect(**DB)
    if not _ready:
        with c.cursor() as cur:
            cur.execute(DDL)
        _ready = True
    return c

PAGE = """<!doctype html><meta charset=utf-8><title>Board</title>
<h2>메모 게시판 <small style="color:#888">served by {{pod}}</small></h2>
<form onsubmit="send(event)"><input id=t placeholder=제목 required>
<input id=c placeholder=내용><button>저장</button></form><ul id=l></ul>
<script>
async function load(){const r=await fetch('/api/memos');const j=await r.json();
l.innerHTML=j.map(m=>`<li>#${m.id} <b>${m.title}</b> ${m.content||''}</li>`).join('')}
async function send(e){e.preventDefault();await fetch('/api/memos',{method:'POST',
headers:{'Content-Type':'application/json'},body:JSON.stringify({title:t.value,content:c.value})});
t.value=c.value='';load()}
load()</script>"""

@app.get("/")
def index():
    return render_template_string(PAGE, pod=POD)

@app.get("/healthz")          # DB 와 무관한 프로브 (DB 장애로 파드가 재시작되지 않도록)
def healthz():
    return "ok"

@app.get("/api/whoami")       # 부하분산 확인용: 응답한 파드 이름 반환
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

@app.get("/api/slow")         # 레이턴시 그래프 확인용 (지연 주입)
def slow():
    time.sleep(float(request.args.get("ms", "300")) / 1000)
    return jsonify(pod=POD)
