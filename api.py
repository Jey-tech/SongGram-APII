from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import requests
import os
import sqlite3

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "playlists.db"
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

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
    try:
        # جستجو در iTunes (بدون نیاز به کلید API)
        url = f"https://itunes.apple.com/search?term={q}&entity=song&limit=5"
        response = requests.get(url, timeout=10)
        
        if response.status_code != 200:
            return {"error": "Failed to connect to iTunes"}
        
        data = response.json()
        if data['resultCount'] == 0:
            return {"error": "No results found"}

        results = []
        for track in data['results']:
            results.append({
                "id": track['trackId'],
                "title": track['trackName'],
                "artist": track['artistName'],
                "cover": track['artworkUrl100'].replace('100x100', '500x500'),
                "preview": track['previewUrl'] # این همون لینک 30 ثانیه‌ایه
            })
        
        return {"results": results}

    except Exception as e:
        return {"error": str(e)}

@app.get("/download/{filename}")
def download_file(filename: str):
    file_path = os.path.join(DOWNLOAD_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type='audio/mpeg')
    return {"error": "File not found"}

@app.get("/trending")
def get_trending():
    return search_songs("top hits 2026")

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
