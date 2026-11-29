import sqlite3
import requests
import feedparser
import re
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from bs4 import BeautifulSoup
from datetime import datetime
import time
import concurrent.futures
import asyncio
from contextlib import asynccontextmanager

DB_NAME = "onmedia.db"
YOUTUBE_API_KEY = "AIzaSyCSReCeTkim18NYXyjfjht9s5hfzr093hs"

# Canales de noticias de Paraguay (IDs públicos)
YOUTUBE_CHANNELS = {
    "Telefuturo": "@TelefuturoPy",
    "NPY": "@npypy",
    "ABC TV Paraguay": "@abctvpy",
    "SNT": "@sntparaguay"
}

RESOLVED_PLAYLISTS = {}

def get_uploads_playlist_id(channel_name, identifier):
    if channel_name in RESOLVED_PLAYLISTS:
        return RESOLVED_PLAYLISTS[channel_name]

    # Si es un ID de canal directo (UC...), lo convierte a playlist de subidas (UU...)
    if identifier.startswith("UC"):
        playlist_id = "UU" + identifier[2:]
        RESOLVED_PLAYLISTS[channel_name] = playlist_id
        return playlist_id

    # Si es un @handle, obtiene el ID real de videos subidos (1 punto de cuota, solo al iniciar)
    handle = identifier if identifier.startswith("@") else f"@{identifier}"
    url = (
        f"https://www.googleapis.com/youtube/v3/channels"
        f"?part=contentDetails&forHandle={handle}&key={YOUTUBE_API_KEY}"
    )
    try:
        res = requests.get(url, timeout=8)
        data = res.json()
        items = data.get("items", [])
        if items:
            playlist_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
            RESOLVED_PLAYLISTS[channel_name] = playlist_id
            print(f"🔗 Canal vinculado ({channel_name} -> {handle}): {playlist_id}")
            return playlist_id
        else:
            print(f"⚠️ No se encontró el canal con handle '{handle}' para {channel_name}")
    except Exception as e:
        print(f"⚠️ Error resolviendo canal ({channel_name}): {e}")

    return None

# --- 1. Base de Datos SaaS ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE, password TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS keywords
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, keyword TEXT, level TEXT,
                 FOREIGN KEY(user_id) REFERENCES users(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS alerts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, time TEXT, source TEXT, headline TEXT, link TEXT UNIQUE, keyword TEXT, level TEXT)''')
    conn.commit()
    conn.close()

# Modelos Pydantic
class UserCreate(BaseModel):
    email: str
    password: str

class KeywordCreate(BaseModel):
    user_id: int
    keyword: str
    level: str

class KeywordUpdate(BaseModel):
    keyword: str
    level: str

class LoginRequest(BaseModel):
    email: str
    password: str

RSS_FEEDS = [
    {"name": "ABC Color - Economía", "url": "https://www.abc.com.py/arc/outboundfeeds/rss/categoria/economia/"},
    {"name": "ABC Color - Nacionales", "url": "https://www.abc.com.py/arc/outboundfeeds/rss/categoria/nacionales/"},
    {"name": "Última Hora", "url": "https://www.ultimahora.com/arc/outboundfeeds/rss/"},
    {"name": "La Nación", "url": "https://www.lanacion.com.py/arc/outboundfeeds/rss/"},
    {"name": "Google News - Heladerías", "url": "https://news.google.com/rss/search?q=heladeria+paraguay&hl=es-419&gl=PY&ceid=PY:es-419"},
    {"name": "Google News - Bancos", "url": "https://news.google.com/rss/search?q=bancos+paraguay&hl=es-419&gl=PY&ceid=PY:es-419"}
]

def clean_html(raw_html):
    if not raw_html:
        return ""
    return BeautifulSoup(raw_html, "html.parser").get_text(strip=True)

def match_keyword(keyword, text):
    # Busca la palabra o frase exacta sin coincidir dentro de otras (ej. evita que "ueno" coincida con "bueno")
    pattern = r'\b' + re.escape(keyword.strip().lower()) + r'\b'
    return re.search(pattern, text) is not None

# --- 2. Scraper de Prensa Digital (RSS) ---
def fetch_and_parse(feed_info, global_keywords):
    alerts = []
    if not global_keywords:
        return alerts

    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'}
        response = requests.get(feed_info["url"], headers=headers, timeout=5)
        response.raise_for_status()
        parsed_feed = feedparser.parse(response.content)

        for entry in parsed_feed.entries:
            title = entry.get('title', '')
            summary = clean_html(entry.get('summary', ''))
            content_to_check = f"{title} {summary}".lower()

            actual_source = feed_info["name"]
            if "Google News" in actual_source:
                if hasattr(entry, 'source') and hasattr(entry.source, 'title'):
                    actual_source = entry.source.title
                elif ' - ' in title:
                    actual_source = title.split(' - ')[-1].strip()
                if ' - ' in title:
                    title = ' - '.join(title.split(' - ')[:-1]).strip()

            source_lower = actual_source.lower()
            if 'ultima' in source_lower or 'última' in source_lower:
                actual_source = 'Última Hora'
            elif 'abc' in source_lower:
                actual_source = 'ABC Color'
            elif 'hoy' in source_lower:
                actual_source = 'Diario HOY'
            elif 'nación' in source_lower or 'nacion' in source_lower:
                actual_source = 'La Nación'

            for kw_data in global_keywords:
                if match_keyword(kw_data['keyword'], content_to_check):
                    published = entry.get('published_parsed')
                    time_str = datetime.fromtimestamp(time.mktime(published)).strftime("%d/%m/%Y %H:%M") if published else datetime.now().strftime("%d/%m/%Y %H:%M")

                    alerts.append({
                        "time": time_str,
                        "source": actual_source,
                        "headline": title,
                        "link": entry.get('link', '#'),
                        "keyword": kw_data['keyword'].upper(),
                        "level": kw_data['level']
                    })
                    break
    except Exception:
        pass
    return alerts

# --- 3. Scraper de TV / YouTube (Optimizado a 1 punto de cuota) ---
def fetch_youtube_alerts(global_keywords):
    alerts = []
    if not global_keywords or not YOUTUBE_API_KEY:
        return alerts

    for channel_name, identifier in YOUTUBE_CHANNELS.items():
        uploads_playlist_id = get_uploads_playlist_id(channel_name, identifier)
        if not uploads_playlist_id:
            continue

        url = (
            f"https://www.googleapis.com/youtube/v3/playlistItems"
            f"?part=snippet&playlistId={uploads_playlist_id}&maxResults=50&key={YOUTUBE_API_KEY}"
        )

        try:
            res = requests.get(url, timeout=8)
            data = res.json()

            if 'error' in data:
                print(f"❌ API YouTube ({channel_name}): {data['error'].get('message')}")
                continue

            items = data.get('items', [])
            print(f"✅ YouTube ({channel_name}): {len(items)} videos analizados")

            for item in items:
                snippet = item.get('snippet', {})
                title = snippet.get('title', '')
                desc = snippet.get('description', '')
                content_to_check = f"{title} {desc}".lower()

                for kw_data in global_keywords:
                    if match_keyword(kw_data['keyword'], content_to_check):
                        video_id = snippet.get('resourceId', {}).get('videoId')
                        if not video_id:
                            continue

                        pub_date = snippet.get('publishedAt', '')
                        try:
                            dt = datetime.fromisoformat(pub_date.replace("Z", "+00:00"))
                            time_str = dt.strftime("%d/%m/%Y %H:%M")
                        except Exception:
                            time_str = datetime.now().strftime("%d/%m/%Y %H:%M")

                        alerts.append({
                            "time": time_str,
                            "source": f"TV / YouTube - {channel_name}",
                            "headline": title,
                            "link": f"https://www.youtube.com/watch?v={video_id}",
                            "keyword": kw_data['keyword'].upper(),
                            "level": kw_data['level']
                        })
                        break
        except Exception as e:
            print(f"⚠️ Error conexión YouTube ({channel_name}): {e}")

    return alerts

def run_scraper_and_save():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT DISTINCT keyword, level FROM keywords")
    # Ordena de más larga a más corta para evaluar "caso ueno" antes que "ueno"
    global_keywords = sorted([dict(row) for row in c.fetchall()], key=lambda x: len(x['keyword']), reverse=True)
    conn.close()

    if not global_keywords:
        return

    alerts = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=9) as executor:
        futures = [executor.submit(fetch_and_parse, feed, global_keywords) for feed in RSS_FEEDS]
        for future in concurrent.futures.as_completed(futures):
            alerts.extend(future.result())

    alerts.extend(fetch_youtube_alerts(global_keywords))

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    for alert in alerts:
        try:
            c.execute('''INSERT INTO alerts (time, source, headline, link, keyword, level)
                         VALUES (?, ?, ?, ?, ?, ?)''',
                      (alert['time'], alert['source'], alert['headline'], alert['link'], alert['keyword'], alert['level']))
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()

async def background_task():
    while True:
        await asyncio.to_thread(run_scraper_and_save)
        await asyncio.sleep(300)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    task = asyncio.create_task(background_task())
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# --- 4. Endpoints del Administrador ---
@app.post("/api/admin/users")
def create_user(user: UserCreate):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (email, password) VALUES (?, ?)", (user.email, user.password))
        conn.commit()
        return {"status": "success"}
    except sqlite3.IntegrityError:
        return {"status": "error", "message": "El correo ya existe"}
    finally:
        conn.close()

@app.get("/api/admin/users")
def get_users():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''
        SELECT u.id, u.email, u.password, 
               GROUP_CONCAT(k.id || '|' || k.keyword || '|' || k.level, ',') as keywords_data
        FROM users u 
        LEFT JOIN keywords k ON u.id = k.user_id 
        GROUP BY u.id
    ''')
    users = [dict(row) for row in c.fetchall()]
    conn.close()
    return users

@app.post("/api/admin/keywords")
def add_keyword(kw: KeywordCreate):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO keywords (user_id, keyword, level) VALUES (?, ?, ?)", (kw.user_id, kw.keyword.lower().strip(), kw.level))
    conn.commit()
    conn.close()
    return {"status": "success"}

@app.put("/api/admin/keywords/{keyword_id}")
def update_keyword(keyword_id: int, kw: KeywordUpdate):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE keywords SET keyword = ?, level = ? WHERE id = ?", (kw.keyword.lower().strip(), kw.level, keyword_id))
    conn.commit()
    conn.close()
    return {"status": "success"}

@app.delete("/api/admin/keywords/{keyword_id}")
def delete_keyword(keyword_id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM keywords WHERE id = ?", (keyword_id,))
    conn.commit()
    conn.close()
    return {"status": "success"}

# --- 5. Endpoints Públicos / Clientes ---
@app.post("/api/login")
def login(req: LoginRequest):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT id, email FROM users WHERE email = ? AND password = ?", (req.email, req.password))
    user = c.fetchone()
    conn.close()

    if user:
        return {"status": "success", "user_id": user["id"], "email": user["email"]}
    return {"status": "error", "message": "Credenciales incorrectas"}

@app.get("/api/news/latest/{user_id}")
def get_user_news(user_id: int):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("SELECT keyword, level FROM keywords WHERE user_id = ?", (user_id,))
    keywords_data = [dict(row) for row in c.fetchall()]
    user_keywords = [k["keyword"].upper() for k in keywords_data]

    if not user_keywords:
        conn.close()
        return {"alerts": [], "total": 0, "keywords": []}

    placeholders = ','.join('?' for _ in user_keywords)
    query = f"SELECT * FROM alerts WHERE keyword IN ({placeholders}) ORDER BY id DESC LIMIT 50"

    c.execute(query, user_keywords)
    alerts = [dict(row) for row in c.fetchall()]
    conn.close()

    return {"alerts": alerts, "total": len(alerts), "keywords": keywords_data}

@app.get("/admin.html")
def serve_admin(): return FileResponse("admin.html")
@app.get("/")
@app.get("/index.html")
def serve_index(): return FileResponse("index.html")
@app.get("/media.html")
def serve_media(): return FileResponse("media.html")