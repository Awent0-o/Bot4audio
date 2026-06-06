import aiohttp
import re
from difflib import SequenceMatcher
from typing import Optional

from api.api import DEEZER_BASE


def normalize_text(text: str) -> str:
    """Нормалізує текст: нижні букви, видалення пунктуації."""
    
    text = text.lower().strip()
    text = re.sub(r'[^\w\s\u0400-\u04FF]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text


async def transliterate_latin_to_cyrillic(text: str) -> str:
    """
    Швидка транслітерація латиниці в кирилицю для запитів типу "guf samurai".
    Якщо текст уже кириличний або не містить латиниці, повертає як є.
    """
    text = text.lower().strip()
    if re.search(r'[\u0400-\u04FF]', text):
        return text
    if not re.search(r'[A-Za-z]', text):
        return text

    TRANSLIT_MAP = {
        'a': 'а', 'b': 'б', 'c': 'с', 'd': 'д', 'e': 'е', 'f': 'ф', 'g': 'г',
        'h': 'х', 'i': 'і', 'j': 'й', 'k': 'к', 'l': 'л', 'm': 'м', 'n': 'н',
        'o': 'о', 'p': 'п', 'q': 'к', 'r': 'р', 's': 'с', 't': 'т', 'u': 'у',
        'v': 'в', 'w': 'в', 'x': 'кс', 'y': 'и', 'z': 'з',
    }

    result = []
    for char in text:
        result.append(TRANSLIT_MAP.get(char, char))
    return ''.join(result)


def get_similarity(str1: str, str2: str) -> float:
    """Розраховує схожість двох текстів від 0 до 1."""
    return SequenceMatcher(None, str1, str2).ratio()


async def match_query_to_track(query: str, artist: str, title: str) -> float:
    """
    Розраховує схожість запиту до треку.
    Враховує: артист, назву пісні, транслітерацію.
    Повертає score від 0 до 1.
    """
    query_norm = normalize_text(query)
    query_trans = await transliterate_latin_to_cyrillic(query_norm)
    artist_norm = normalize_text(artist)
    title_norm = normalize_text(title)

    query_parts = query_norm.split()
    query_trans_parts = query_trans.split()

    artist_score = 0
    title_score = 0

    for part in query_parts + query_trans_parts:
        score = get_similarity(part, artist_norm)
        if score > artist_score:
            artist_score = score
        score = get_similarity(part, title_norm)
        if score > title_score:
            title_score = score

    for part in query_parts:
        if part in artist_norm:
            artist_score = max(artist_score, 0.8)
        if part in title_norm:
            title_score = max(title_score, 0.8)

    for part in query_trans_parts:
        if part in artist_norm:
            artist_score = max(artist_score, 0.8)
        if part in title_norm:
            title_score = max(title_score, 0.8)

    final_score = (artist_score * 0.4) + (title_score * 0.6)
    return final_score


async def search_tracks_smart(query: str, limit: int = 30) -> list[dict]:
    """Search tracks on Deezer. Returns list of track dicts sorted by relevance to query."""
    url = f"{DEEZER_BASE}/search"
    params = {"q": query, "limit": min(limit * 3, 100), "output": "json"}
    async with aiohttp.ClientSession() as s:
        async with s.get(url, params=params) as r:
            data = await r.json()

    tracks = []
    for item in data.get("data", []):
        track = {
            "id": str(item["id"]),
            "title": item["title"],
            "artist": item["artist"]["name"],
            "album": item.get("album", {}).get("title", ""),
            "duration": item.get("duration", 0),
            "cover": item.get("album", {}).get("cover_medium", ""),
            "link": item.get("link", ""),
        }
        relevance = await match_query_to_track(query, track["artist"], track["title"])
        track["_relevance"] = relevance
        tracks.append(track)

    tracks.sort(key=lambda t: t["_relevance"], reverse=True)
    for track in tracks:
        del track["_relevance"]
    return tracks[:limit]


async def find_deezer_track_smart(artist: str, title: str) -> Optional[dict]:
    query = f"{artist} {title}"
    results = await search_tracks_smart(query, limit=5)
    if not results:
        return None
    best_match = results[0]
    relevance = await match_query_to_track(query, best_match["artist"], best_match["title"])
    if relevance > 0.5:
        return best_match
    return best_match if results else None
