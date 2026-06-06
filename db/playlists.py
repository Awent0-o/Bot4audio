import json
import os
import uuid
from datetime import datetime
from api.api import DB_PATH

def _load() -> dict:
    os.makedirs("db", exist_ok=True)
    if not os.path.exists(DB_PATH):
        return {}
    with open(DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def _save(data: dict):
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ─── Playlists ────────────────────────────────────────────────

def get_playlists(user_id: int) -> list:
    data = _load()
    user_pls = data.get(str(user_id), {})
    return [{"id": k, **v} for k, v in user_pls.items()]

def get_playlist(user_id: int, pl_id: str) -> dict | None:
    data = _load()
    return data.get(str(user_id), {}).get(pl_id)

def create_playlist(user_id: int, name: str) -> str:
    data = _load()
    uid = str(user_id)
    pl_id = str(uuid.uuid4())[:8]
    if uid not in data:
        data[uid] = {}
    data[uid][pl_id] = {
        "name": name,
        "tracks": [],
        "share_code": str(uuid.uuid4())[:12],
        "created_at": datetime.now().isoformat()
    }
    _save(data)
    return pl_id

def rename_playlist(user_id: int, pl_id: str, new_name: str):
    data = _load()
    data[str(user_id)][pl_id]["name"] = new_name
    _save(data)

def delete_playlist(user_id: int, pl_id: str):
    data = _load()
    data.get(str(user_id), {}).pop(pl_id, None)
    _save(data)

# ─── Tracks ───────────────────────────────────────────────────

def add_track(user_id: int, pl_id: str, track_id: str, title: str):
    data = _load()
    tracks = data[str(user_id)][pl_id]["tracks"]
    if not any(t["track_id"] == track_id for t in tracks):
        tracks.append({"track_id": track_id, "title": title})
    _save(data)

def remove_track(user_id: int, pl_id: str, track_id: str):
    data = _load()
    tracks = data[str(user_id)][pl_id]["tracks"]
    data[str(user_id)][pl_id]["tracks"] = [
        t for t in tracks if t["track_id"] != track_id
    ]
    _save(data)

def get_tracks(user_id: int, pl_id: str) -> list:
    data = _load()
    return data.get(str(user_id), {}).get(pl_id, {}).get("tracks", [])

# ─── Sharing ──────────────────────────────────────────────────

def find_by_share_code(code: str) -> dict | None:
    data = _load()
    for user_id, playlists in data.items():
        for pl_id, pl in playlists.items():
            if pl.get("share_code") == code:
                return {"user_id": user_id, "pl_id": pl_id, "playlist": pl}
    return None

def clone_playlist(to_user_id: int, source_pl: dict, name: str) -> str:
    data = _load()
    uid = str(to_user_id)
    pl_id = str(uuid.uuid4())[:8]
    if uid not in data:
        data[uid] = {}
    data[uid][pl_id] = {
        "name": name,
        "tracks": source_pl["tracks"].copy(),
        "share_code": str(uuid.uuid4())[:12],
        "created_at": datetime.now().isoformat()
    }
    _save(data)
    return pl_id
