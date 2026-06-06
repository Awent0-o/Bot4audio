import aiohttp
import os
import asyncio
from typing import Optional
from api.api import DEEZER_BASE, LASTFM_BASE, DOWNLOADS_DIR
from .search import search_tracks_smart, find_deezer_track_smart

# Aliases для сумісності з кодом
search_tracks = search_tracks_smart
find_deezer_track = find_deezer_track_smart

# ─── Deezer ───────────────────────────────────────────────────

async def get_chart_tracks(limit: int = 10) -> list[dict]:
    """Global Deezer chart."""
    url = f"{DEEZER_BASE}/chart/0/tracks"
    params = {"limit": limit}
    async with aiohttp.ClientSession() as s:
        async with s.get(url, params=params) as r:
            data = await r.json()
    tracks = []
    for i, item in enumerate(data.get("data", []), 1):
        tracks.append({
            "pos": i,
            "id": str(item["id"]),
            "title": item["title"],
            "artist": item["artist"]["name"],
            "cover": item.get("album", {}).get("cover_medium", ""),
        })
    return tracks
 
 
# ─── yt-dlp (full track download) ────────────────────────────
 
async def download_full_track(artist: str, title: str) -> Optional[str]:
    """
    Download full track from YouTube Music via yt-dlp.
    Returns path to downloaded mp3 file, or None on failure.
    Requires yt-dlp installed: pip install yt-dlp
    """
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
 
    query   = f"{artist} {title} audio"
    out_tpl = os.path.join(DOWNLOADS_DIR, "%(id)s.%(ext)s")
 
    cmd = [
        "yt-dlp",
        f"ytsearch1:{query}",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "0",          # best quality
        "--output", out_tpl,
        "--no-playlist",
        "--quiet",
        "--no-warnings",
        "--print", "after_move:filepath", # print final path
    ]
 
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
 
    if proc.returncode != 0:
        return None
 
    path = stdout.decode().strip().splitlines()[-1]
    return path if os.path.exists(path) else None
 
 
async def cleanup_file(path: str):
    """Delete downloaded file after sending."""
    try:
        os.remove(path)
    except OSError:
        pass
 
 
# ─── Last.FM ──────────────────────────────────────────────────
 
async def lastfm_similar(artist: str, track: str, api_key: str, limit: int = 5) -> list[dict]:
    """Get similar tracks from Last.FM for radio station logic."""
    params = {
        "method": "track.getSimilar",
        "artist": artist,
        "track": track,
        "api_key": api_key,
        "format": "json",
        "limit": limit,
    }
    async with aiohttp.ClientSession() as s:
        async with s.get(LASTFM_BASE, params=params) as r:
            data = await r.json()
    similar = []
    for t in data.get("similartracks", {}).get("track", []):
        similar.append({
            "title": t["name"],
            "artist": t["artist"]["name"],
        })
    return similar
 
 
async def lastfm_track_info(artist: str, track: str, api_key: str) -> Optional[dict]:
    """Get track info/tags from Last.FM."""
    params = {
        "method": "track.getInfo",
        "artist": artist,
        "track": track,
        "api_key": api_key,
        "format": "json",
    }
    async with aiohttp.ClientSession() as s:
        async with s.get(LASTFM_BASE, params=params) as r:
            data = await r.json()
    t = data.get("track")
    if not t:
        return None
    tags = [tag["name"] for tag in t.get("toptags", {}).get("tag", [])[:3]]
    return {
        "listeners": t.get("listeners", "?"),
        "playcount": t.get("playcount", "?"),
        "tags": tags,
        "summary": t.get("wiki", {}).get("summary", "").split("<a")[0].strip() if t.get("wiki") else "",
    }


async def lastfm_tag_top_tracks(tag: str, api_key: str, limit: int = 30) -> list[dict]:
    """Get top tracks for a Last.FM tag (genre)."""
    params = {
        "method": "tag.getTopTracks",
        "tag": tag,
        "api_key": api_key,
        "format": "json",
        "limit": limit,
    }
    async with aiohttp.ClientSession() as s:
        async with s.get(LASTFM_BASE, params=params) as r:
            data = await r.json()
    tracks = []
    for item in data.get("tracks", {}).get("track", []):
        tracks.append({
            "id": f"lastfm_{item['name']}_{item['artist']['name']}",  # fake id
            "title": item["name"],
            "artist": item["artist"]["name"],
            "album": "",
            "duration": 0,
            "cover": "",
            "link": item.get("url", ""),
        })
    return tracks


async def search_playlists(query: str, limit: int = 5) -> list[dict]:
    """Search Deezer playlists by query."""
    url = f"{DEEZER_BASE}/search/playlist"
    params = {"q": query, "limit": limit, "output": "json"}
    async with aiohttp.ClientSession() as s:
        async with s.get(url, params=params) as r:
            data = await r.json()
    return [
        {
            "id": str(item["id"]),
            "title": item["title"],
            "creator": item.get("user", {}).get("name", ""),
            "nb_tracks": item.get("nb_tracks", 0),
            "link": item.get("link", ""),
        }
        for item in data.get("data", [])
    ]


async def get_playlist_tracks(playlist_id: str, limit: int = 30) -> list[dict]:
    """Get tracks from a Deezer playlist."""
    url = f"{DEEZER_BASE}/playlist/{playlist_id}/tracks"
    params = {"limit": limit, "output": "json"}
    async with aiohttp.ClientSession() as s:
        async with s.get(url, params=params) as r:
            data = await r.json()
    tracks = []
    for item in data.get("data", []):
        tracks.append({
            "id": str(item["id"]),
            "title": item["title"],
            "artist": item["artist"]["name"],
            "album": item.get("album", {}).get("title", ""),
            "duration": item.get("duration", 0),
            "cover": item.get("album", {}).get("cover_medium", ""),
            "link": item.get("link", ""),
        })
    return tracks