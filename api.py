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

# ✅ API جدید: گرفتن پلی‌لیست شخصی کاربر
@app.get("/user_playlist")
def get_user_playlist(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, file_id FROM user_songs WHERE user_id = ?", (user_id,))
    songs = cursor.fetchall()
    conn.close()

    results = []
    for song in songs:
        results.append({
            "id": song[0],
            "title": song[1],
            "file_id": song[2] # این همون file_id تلگرامه
        })
    return {"results": results}