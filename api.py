from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import yt_dlp
import imageio_ffmpeg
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

# پیدا کردن مسیر FFmpeg نصب شده با پکیج پایتون
FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()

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
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(DOWNLOAD_DIR, '%(id)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '320',
        }],
        'ffmpeg_location': FFMPEG_PATH, # 👈 استفاده از FFmpeg نصب شده
        'quiet': True,
        'no_warnings': True,
        'default_search': 'ytsearch1',
        'noplaylist': True,
        'cookiefile': 'cookies.txt',
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(q, download=True)
            if 'entries' in info:
                info = info['entries'][0]
            
            mp3_path = os.path.join(DOWNLOAD_DIR, f"{info['id']}.mp3")
            
            return {
                "results": [{
                    "id": info['id'],
                    "title": info.get('title', 'Unknown'),
                    "artist": info.get('uploader', 'Unknown'),
                    "cover": info.get('thumbnail', 'https://via.placeholder.com/140'),
                    "preview": f"/download/{info['id']}.mp3"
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
    return search_songs("trending music 2026")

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
