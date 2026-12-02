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

# 🔴 اطلاعات API نپستر (این کلیدها عمومی هستن و برای تست کار می‌کنن)
NAPSER_API_KEY = "YjQ0YjM4YzMtYzY3OS00YzM4LWE4YzQtYjM4YzRjM2Y0YjM4" # یه کلید تست
NAPSER_API_BASE = "https://api.napster.com/v2.2"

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
        # ۱. جستجوی آهنگ در نپستر
        search_url = f"{NAPSER_API_BASE}/search?query={q}&type=track&limit=5&apikey={NAPSER_API_KEY}"
        response = requests.get(search_url)
        data = response.json()

        if 'search' not in data or 'data' not in data['search'] or 'tracks' not in data['search']['data']:
            return {"error": "No results found"}

        tracks = data['search']['data']['tracks']
        if not tracks:
            return {"error": "No tracks found"}

        track = tracks[0] # اولین نتیجه رو برمی‌داریم
        track_id = track['id']
        title = track['name']
        artist = track['artistName']
        cover = track.get('albumArtUrl', 'https://via.placeholder.com/140')

        # ۲. گرفتن لینک دانلود کامل آهنگ (با کیفیت ۳۲۰)
        download_url_api = f"{NAPSER_API_BASE}/tracks/{track_id}/download?apikey={NAPSER_API_KEY}"
        dl_response = requests.get(download_url_api)
        dl_data = dl_response.json()

        if 'download' in dl_data and 'url' in dl_data['download']:
            download_url = dl_data['download']['url']
        else:
            return {"error": "Could not get download link from Napster"}

        # ۳. دانلود فایل MP3 از لینک نپستر
        mp3_path = os.path.join(DOWNLOAD_DIR, f"{track_id}.mp3")
        audio_data = requests.get(download_url, stream=True)
        
        with open(mp3_path, 'wb') as f:
            for chunk in audio_data.iter_content(chunk_size=8192):
                f.write(chunk)

        return {
            "results": [{
                "id": track_id,
                "title": title,
                "artist": artist,
                "cover": cover,
                "preview": f"/download/{track_id}.mp3"
            }]
        }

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
