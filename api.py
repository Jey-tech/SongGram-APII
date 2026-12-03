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
    # جدول آهنگ‌ها
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            file_id TEXT,
            title TEXT
        )
    ''')
    # جدول کاربران و توکن‌ها (جدید)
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

# --- مسیرهای جدید برای کاربران و تسک‌ها ---

@app.get("/user_profile")
def get_user_profile(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT balance, completed_tasks FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        # اگر کاربر جدید بود، بساز
        cursor.execute("INSERT INTO users (user_id, balance, completed_tasks) VALUES (?, ?, ?)", (user_id, 0, ""))
        conn.commit()
        return {"user_id": user_id, "balance": 0, "completed_tasks": []}
    
    conn.close()
    return {
        "user_id": user_id, 
        "balance": user[0], 
        "completed_tasks": user[1].split(",") if user[1] else []
    }

@app.post("/complete_task")
def complete_task(user_id: int, task_id: str, reward: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # چک کردن اینکه کاربر وجود داره
    cursor.execute("SELECT balance, completed_tasks FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        cursor.execute("INSERT INTO users (user_id, balance, completed_tasks) VALUES (?, ?, ?)", (user_id, 0, ""))
        user = (0, "")
    
    completed = user[1].split(",") if user[1] else []
    
    # اگر تسک قبلا انجام نشده بود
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
