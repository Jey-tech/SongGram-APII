from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import requests
import sqlite3
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DEEZER_API = "https://api.deezer.com"
DB_PATH = "playlists.db"

# ✅ ساخت دیتابیس در صورت وجود نداشتن (برای Render)
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            file_id TEXT,
            title TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@app.get("/search")
def search_songs(q: str = Query(...)):
    url = f"{DEEZER_API}/search?q={q}&limit=10"
    response = requests.get(url)
    data = response.json()
    results = []
    for track in data.get('data', []):
        results.append({
            "id": track['id'],
            "title": track['title'],
            "artist": track['artist']['name'],
            "cover": track['album']['cover_medium'],
            "preview": track['preview']
        })
    return {"results": results}

@app.get("/trending")
def get_trending():
    url = f"{DEEZER_API}/chart/0/tracks?limit=10"
    response = requests.get(url)
    data = response.json()
    results = []
    for track in data.get('data', []):
        results.append({
            "id": track['id'],
            "title": track['title'],
            "artist": track['artist']['name'],
            "cover": track['album']['cover_medium'],
            "preview": track['preview']
        })
    return {"results": results}

# ✅ اضافه کردن مسیر برای ذخیره آهنگ از ربات
@app.post("/add_song")
def add_song(user_id: int, file_id: str, title: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO user_songs (user_id, file_id, title) VALUES (?, ?, ?)", (user_id, file_id, title))
    conn.commit()
    conn.close()
    return {"status": "success"}

@app.get("/user_playlist")
def get_user_playlist(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, file_id FROM user_songs WHERE user_id = ?", (user_id,))
    songs = cursor.fetchall()
    conn.close()
    return {"results": [{"id": s[0], "title": s[1], "file_id": s[2]} for s in songs]}
