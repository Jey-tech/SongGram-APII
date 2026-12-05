from fastapi import FastAPI, Query, UploadFile, File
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
            title TEXT,
            file_url TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            balance INTEGER DEFAULT 0,
            completed_tasks TEXT DEFAULT ''
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# --- مسیرهای موزیک ---

@app.get("/search")
def search_songs(q: str = Query(...)):
    try:
        itunes_url = f"https://itunes.apple.com/search?term={q}&entity=song&limit=1"
        response = requests.get(itunes_url)
        data = response.json()
        if data['resultCount'] == 0: return {"error": "No results found"}
        track = data['results'][0]
        return {
            "results": [{
                "id": track['trackId'],
                "title": track['trackName'],
                "artist": track['artistName'],
                "cover": track['artworkUrl100'].replace('100x100', '500x500'),
                "preview": track['previewUrl']
            }]
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/trending")
def get_trending():
    return search_songs("top hits 2026")

@app.post("/upload_audio")
async def upload_audio(user_id: int, title: str, file: UploadFile = File(...)):
    try:
        file_location = os.path.join(DOWNLOAD_DIR, f"{user_id}_{title}.mp3")
        with open(file_location, "wb+") as file_object:
            file_object.write(await file.read())
        
        file_url = f"/download/{user_id}_{title}.mp3"
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO user_songs (user_id, file_id, title, file_url) VALUES (?, ?, ?, ?)", (user_id, "uploaded", title, file_url))
        conn.commit()
        conn.close()
        
        return {"status": "success", "file_url": file_url}
    except Exception as e:
        return {"error": str(e)}

@app.get("/download/{filename}")
def download_file(filename: str):
    file_path = os.path.join(DOWNLOAD_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type='audio/mpeg')
    return {"error": "File not found"}

@app.get("/user_playlist")
def get_user_playlist(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, file_url FROM user_songs WHERE user_id = ?", (user_id,))
    songs = cursor.fetchall()
    conn.close()
    return {"results": [{"id": s[0], "title": s[1], "file_url": s[2]} for s in songs]}

# 🔴 مسیر جدید برای حذف آهنگ
@app.delete("/delete_song/{song_id}")
def delete_song(song_id: int, user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_songs WHERE id = ? AND user_id = ?", (song_id, user_id))
    conn.commit()
    conn.close()
    return {"status": "deleted"}

# --- مسیرهای کاربران ---

@app.get("/user_profile")
def get_user_profile(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT balance, completed_tasks FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        cursor.execute("INSERT INTO users (user_id, balance, completed_tasks) VALUES (?, ?, ?)", (user_id, 0, ""))
        conn.commit()
        conn.close()
        return {"user_id": user_id, "balance": 0, "completed_tasks": []}
    conn.close()
    return {"user_id": user_id, "balance": user[0], "completed_tasks": user[1].split(",") if user[1] else []}

@app.post("/complete_task")
def complete_task(user_id: int, task_id: str, reward: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT balance, completed_tasks FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        cursor.execute("INSERT INTO users (user_id, balance, completed_tasks) VALUES (?, ?, ?)", (user_id, 0, ""))
        user = (0, "")
    completed = user[1].split(",") if user[1] else []
    if task_id not in completed:
        completed.append(task_id)
        new_balance = user[0] + reward
        new_tasks = ",".join(completed)
        cursor.execute("UPDATE users SET balance = ?, completed_tasks = ? WHERE user_id = ?", (new_balance, new_tasks, user_id))
        conn.commit()
        conn.close()
        return {"status": "success", "new_balance": new_balance}
    else:
        conn.close()
        return {"status": "already_done"}
