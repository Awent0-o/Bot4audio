import asyncio
from aiogram import F
from aiogram.types import (
    Message, CallbackQuery,
    BufferedInputFile
)
from aiogram.filters import CommandStart, Command

from api.api import bot, dp, LASTFM_KEY
from db.users import get_lang, set_lang, get_state, set_state, get_state_data, set_state_data
from db.playlists import (
    get_playlists, get_playlist, create_playlist, rename_playlist, delete_playlist,
    add_track, remove_track, get_tracks, find_by_share_code, clone_playlist,
)

from music.music import (
    search_tracks, get_chart_tracks,
    lastfm_similar, find_deezer_track,
    download_full_track, cleanup_file,
    lastfm_tag_top_tracks, lastfm_tag_top_tracks, search_playlists, get_playlist_tracks,
)
from .keyboards import (
    LANG_KB, MAIN_KB,
    search_results_kb, track_actions_kb, add_to_playlist_kb,
    playlists_kb, playlist_detail_kb, playlist_track_kb,
    station_kb, genres_kb, subgenres_kb, charts_kb,
    settings_kb
)
from .i18n import t

# ─── Active stations tracking ─────────────────────────────────
active_stations = {}  # {uid: asyncio.Task}

# ─── Genre tag mapping for Last.FM ───────────────────────────
GENRE_TAG_MAP = {
    "us rap": "hip hop",
    "ru rap": "russian rap",
    "french rap": "french rap",
    "trap": "trap",
    "drill": "drill",
    "classic rock": "classic rock",
    "metal": "metal",
    "indie rock": "indie rock",
    "alternative rock": "alternative rock",
    "house": "house",
    "techno": "techno",
    "edm": "electronic",
    "lofi": "lo-fi",
    "pop": "pop",
    "rnb": "r&b",
    "jazz": "jazz",
    "soul": "soul",
}
 
# ─── Helpers ──────────────────────────────────────────────────
 
def lang(uid: int) -> str:
    return get_lang(uid) or "en"
 
 
def fmt_duration(secs: int) -> str:
    return f"{secs // 60}:{secs % 60:02d}"
 
 
async def send_main(target, uid: int):
    """Send main menu to Message or CallbackQuery."""
    txt = t(lang(uid), "main_menu")
    if isinstance(target, CallbackQuery):
        await target.message.edit_text(txt, reply_markup=MAIN_KB)
    else:
        await target.answer(txt, reply_markup=MAIN_KB)
 
 
# ─── /start ───────────────────────────────────────────────────
 
@dp.message(CommandStart())
async def cmd_start(msg: Message):
    uid = msg.from_user.id
    if not get_lang(uid):
        await msg.answer(t("en", "welcome"), reply_markup=LANG_KB)
    else:
        await send_main(msg, uid)
 
 
# ─── /import <code> ───────────────────────────────────────────
 
@dp.message(Command("import"))
async def cmd_import(msg: Message):
    uid  = msg.from_user.id
    args = msg.text.split(maxsplit=1)
    if len(args) < 2:
        return await msg.answer("Usage: /import <share_code>")
    found = find_by_share_code(args[1].strip())
    if not found:
        return await msg.answer(t(lang(uid), "pl_import_fail"))
    pl = found["playlist"]
    clone_playlist(uid, pl, pl["name"] + " (copy)")
    await msg.answer(t(lang(uid), "pl_import_ok", name=pl["name"]))
 
 
# ─── Callback dispatcher ──────────────────────────────────────
 
@dp.callback_query()
async def on_callback(cb: CallbackQuery):
    uid  = cb.from_user.id
    data = cb.data
    l    = lang(uid)
 
    await cb.answer()   # dismiss loading spinner
 
    # ── Language selection ────────────────────────────────────
    if data.startswith("lang:"):
        code = data.split(":")[1]
        set_lang(uid, code)
        set_state(uid, None)
        await cb.message.edit_text(t(code, "lang_set"))
        await send_main(cb, uid)
 
    # ── Navigation ────────────────────────────────────────────
    elif data == "go:main":
        set_state(uid, None)
        await send_main(cb, uid)
 
    elif data == "go:search" or data == "go:search_back":
        set_state(uid, "search")
        await cb.message.edit_text(t(l, "search_prompt"))
 
    elif data == "go:playlists":
        set_state(uid, None)
        pls = get_playlists(uid)
        txt = t(l, "playlists_title") if pls else t(l, "no_playlists")
        await cb.message.edit_text(txt, reply_markup=playlists_kb(pls))
 
    elif data == "go:station":
        set_state(uid, "station")
        await cb.message.edit_text(t(l, "station_prompt"))
 
    elif data == "go:genres":
        await cb.message.edit_text(t(l, "genres_title"), reply_markup=genres_kb())
 
    elif data == "go:charts":
        await cb.message.edit_text("⏳ Loading charts…")
        tracks = await get_chart_tracks(50)
        set_state_data(uid, charts=tracks, current_chart_page=0)
        await cb.message.edit_text(t(l, "charts_title"), reply_markup=charts_kb(tracks, page=0))
 
    elif data == "go:settings":
        await cb.message.edit_text(t(l, "settings_title"), reply_markup=settings_kb(l))
 
    elif data == "change_lang":
        await cb.message.edit_text(t(l, "welcome"), reply_markup=LANG_KB)
 
    # ── Search pagination ─────────────────────────────────────
    elif data.startswith("page:"):
        page = int(data.split(":")[1])
        sd = get_state_data(uid)
        tracks = sd.get("results", [])
        if tracks:
            set_state_data(uid, current_page=page)
            await cb.message.edit_text(
                f"🔍 Results (page {page + 1}):",
                reply_markup=search_results_kb(tracks, page=page)
            )
    
    # ── Charts pagination ─────────────────────────────────────
    elif data.startswith("chart_page:"):
        page = int(data.split(":")[1])
        sd = get_state_data(uid)
        tracks = sd.get("charts", [])
        if tracks:
            set_state_data(uid, current_chart_page=page)
            await cb.message.edit_text(
                t(l, "charts_title"),
                reply_markup=charts_kb(tracks, page=page)
            )
    
    # ── No-op callback (for disabled buttons) ──────────────────
    elif data == "noop":
        pass
 
    # ── Track view ────────────────────────────────────────────
    elif data.startswith("track:"):
        track_id = data.split(":")[1]
        # Find track info — search by ID via stored state or re-fetch
        sd = get_state_data(uid)
        track = next((tr for tr in sd.get("results", []) if tr["id"] == track_id), None)
        if not track:
            track = next((tr for tr in sd.get("charts", []) if tr["id"] == track_id), None)
        if not track:
            # fallback: search by id
            results = await search_tracks(track_id, 1)
            track   = results[0] if results else None
        if not track:
            return await cb.message.edit_text("Track not found.")
 
        # Save track and immediately send it
        set_state_data(uid, current_track=track)
        
        artist = track.get("artist", "")
        title  = track.get("title", "")
        
        status_msg = await cb.message.answer(t(l, "sending"))
        
        path = await download_full_track(artist, title)
        if not path:
            await status_msg.delete()
            return await cb.message.answer(t(l, "no_track_file"))
        
        caption = f"🎵 *{artist}* — {title}"
        with open(path, "rb") as f:
            await bot.send_audio(
                uid,
                audio=BufferedInputFile(f.read(), filename=f"{artist} - {title}.mp3"),
                caption=caption,
                title=title,
                performer=artist,
            )
        await status_msg.delete()
        await cleanup_file(path)
        
        # Show action buttons under the track
        pls = get_playlists(uid)
        await cb.message.answer(
            t(l, "track_options"),
            reply_markup=track_actions_kb(track_id, pls)
        )
 
    # ── Send full track via yt-dlp ────────────────────────────
    elif data.startswith("send:"):
        track_id = data.split(":")[1]
        sd       = get_state_data(uid)
        track    = sd.get("current_track") or {}
 
        artist = track.get("artist", "")
        title  = track.get("title", "")
 
        status_msg = await cb.message.answer(t(l, "sending"))
 
        path = await download_full_track(artist, title)
        if not path:
            await status_msg.delete()
            return await cb.message.answer(t(l, "no_track_file"))
 
        caption = f"🎵 *{artist}* — {title}"
        with open(path, "rb") as f:
            await bot.send_audio(
                uid,
                audio=BufferedInputFile(f.read(), filename=f"{artist} - {title}.mp3"),
                caption=caption,
                title=title,
                performer=artist,
            )
        await status_msg.delete()
        await cleanup_file(path)
 
    # ── Add to playlist — choose playlist ─────────────────────
    elif data.startswith("addto:"):
        track_id = data.split(":")[1]
        pls = get_playlists(uid)
        await cb.message.edit_text(
            "📋 Choose a playlist:",
            reply_markup=add_to_playlist_kb(track_id, pls)
        )
 
    elif data.startswith("pl_back:"):
        track_id = data.split(":")[1]
        pls = get_playlists(uid)
        await cb.message.edit_text(
            t(l, "track_options"),
            reply_markup=track_actions_kb(track_id, pls)
        )
 
    elif data.startswith("pl_add:"):
        _, pl_id, track_id = data.split(":")
        sd    = get_state_data(uid)
        track = sd.get("current_track", {})
        pl    = get_playlist(uid, pl_id)
        if pl:
            add_track(uid, pl_id, track_id, f"{track.get('artist','?')} — {track.get('title','?')}")
            await cb.message.edit_text(t(l, "added_to_pl", name=pl["name"]))
 
    # ── Playlist open ─────────────────────────────────────────
    elif data.startswith("pl_open:"):
        pl_id  = data.split(":")[1]
        pl     = get_playlist(uid, pl_id)
        tracks = get_tracks(uid, pl_id)
        if not pl:
            return await cb.message.edit_text("Playlist not found.")
        if tracks:
            txt = t(l, "pl_tracks", name=pl["name"], count=len(tracks))
        else:
            txt = t(l, "pl_empty", name=pl["name"])
        await cb.message.edit_text(txt, reply_markup=playlist_detail_kb(pl_id, tracks))
 
    elif data.startswith("pl_track:"):
        _, pl_id, track_id = data.split(":")
        tracks = get_tracks(uid, pl_id)
        track  = next((tr for tr in tracks if tr["track_id"] == track_id), None)
        if track:
            set_state_data(uid, current_track={"id": track_id, "title": track["title"], "artist": "", "album": "", "duration": 0, "preview": ""})
        await cb.message.edit_text(
            f"🎵 {track['title'] if track else track_id}",
            reply_markup=playlist_track_kb(pl_id, track_id)
        )
 
    elif data.startswith("pl_play:"):
        pl_id  = data.split(":")[1]
        tracks = get_tracks(uid, pl_id)
        if not tracks:
            return await cb.answer("Playlist is empty.")
        first      = tracks[0]
        parts      = first["title"].split(" — ", 1)
        p_artist   = parts[0] if len(parts) == 2 else ""
        p_title    = parts[1] if len(parts) == 2 else first["title"]
        status_msg = await cb.message.answer(t(l, "sending"))
        path = await download_full_track(p_artist, p_title)
        if not path:
            await status_msg.delete()
            return await cb.message.answer(t(l, "no_track_file"))
        with open(path, "rb") as f:
            await bot.send_audio(uid, audio=BufferedInputFile(f.read(), filename="track.mp3"),
                                 caption=f"🎵 {first['title']}", title=p_title, performer=p_artist)
        await status_msg.delete()
        await cleanup_file(path)
 
    elif data.startswith("pl_remove:"):
        _, pl_id, track_id = data.split(":")
        remove_track(uid, pl_id, track_id)
        tracks = get_tracks(uid, pl_id)
        pl     = get_playlist(uid, pl_id)
        await cb.message.edit_text(
            t(l, "pl_removed"),
            reply_markup=playlist_detail_kb(pl_id, tracks)
        )
 
    elif data.startswith("pl_share:"):
        pl_id = data.split(":")[1]
        pl    = get_playlist(uid, pl_id)
        if pl:
            await cb.message.answer(t(l, "pl_share", code=pl["share_code"]))
 
    elif data == "pl_new":
        set_state(uid, "pl_new_name")
        await cb.message.edit_text(t(l, "pl_new_prompt"))
 
    elif data.startswith("pl_delete:"):
        pl_id = data.split(":")[1]
        delete_playlist(uid, pl_id)
        pls = get_playlists(uid)
        await cb.message.edit_text(t(l, "pl_deleted"), reply_markup=playlists_kb(pls))
 
    elif data.startswith("pl_rename:"):
        pl_id = data.split(":")[1]
        set_state(uid, "pl_rename")
        set_state_data(uid, rename_pl_id=pl_id)
        await cb.message.edit_text(t(l, "pl_rename_prompt"))
 
    # ── Station ───────────────────────────────────────────────
    elif data.startswith("station_start:"):
        track_id = data.split(":")[1]
        sd       = get_state_data(uid)
        track    = sd.get("current_track", {})
        
        # Cancel any existing station
        if uid in active_stations:
            active_stations[uid].cancel()
        
        # Start new station loop
        set_state(uid, "station")
        await _run_station(cb.message, uid, l, track.get("artist",""), track.get("title",""))
        
        # Start background task for continuous playback
        task = asyncio.create_task(_station_loop(uid, l))
        active_stations[uid] = task
    
    elif data == "station_stop":
        if uid in active_stations:
            active_stations[uid].cancel()
            del active_stations[uid]
        set_state(uid, None)
        await send_main(cb, uid)


 
    # ── Genres ────────────────────────────────────────────────
    elif data.startswith("genre_cat:"):
        cat = data[len("genre_cat:"):]
        await cb.message.edit_text(t(l, "subgenre_title", genre=cat), reply_markup=subgenres_kb(cat))
 
    elif data.startswith("genre_search:"):
        query  = data[len("genre_search:"):]
        tag = GENRE_TAG_MAP.get(query, query)  # map to Last.FM tag
        await cb.message.edit_text(t(l, "searching"))
        
        # Try Last.FM first (tags usually work better for genres)
        tracks = await lastfm_tag_top_tracks(tag, LASTFM_KEY, 30)
        
        # If Last.FM didn't find anything, try Deezer
        if not tracks:
            tracks = await deezer_tag_top_tracks(tag, 30)
        
        # Last resort: regular search
        if not tracks:
            tracks = await search_tracks(query, 30)
        
        if not tracks:
            return await cb.message.edit_text(t(l, "no_results"), reply_markup=MAIN_KB)
        
        set_state_data(uid, results=tracks, current_page=0)
        await cb.message.edit_text(
            f"🎸 *{query.title()}* — top results:",
            reply_markup=search_results_kb(tracks, page=0)
        )
 
 
# ─── Station helper ───────────────────────────────────────────
 
async def _run_station(msg: Message, uid: int, l: str, artist: str, title: str):
    similar = await lastfm_similar(artist, title, LASTFM_KEY, limit=10)
    if not similar:
        return await msg.answer(t(l, "no_similar"))
    # Find first on Deezer
    nxt = similar.pop(0)
    found = await find_deezer_track(nxt["artist"], nxt["title"])
    if not found:
        return await msg.answer(t(l, "no_similar"))
    set_state_data(uid, station_queue=similar, current_track=found, sent_track_ids=[found.get("id", "")])
    await msg.answer(
        t(l, "station_now", title=found["title"], artist=found["artist"]),
        reply_markup=station_kb()
    )


async def _station_loop(uid: int, l: str):
    """Continuously send tracks from the station."""
    try:
        while True:
            await asyncio.sleep(2)  # Small delay between checks
            
            sd = get_state_data(uid)
            track = sd.get("current_track") or {}
            queue = sd.get("station_queue", [])
            sent_ids = set(sd.get("sent_track_ids", []))
            
            if not track:
                continue
            
            artist = track.get("artist", "")
            title = track.get("title", "")
            track_id = track.get("id", "")
            
            # Download and send track
            path = await download_full_track(artist, title)
            if path:
                try:
                    caption = f"🎵 *{artist}* — {title}"
                    with open(path, "rb") as f:
                        await bot.send_audio(
                            uid,
                            audio=BufferedInputFile(f.read(), filename=f"{artist} - {title}.mp3"),
                            caption=caption,
                            title=title,
                            performer=artist,
                        )
                    await cleanup_file(path)
                    # Mark this track as sent
                    sent_ids.add(track_id)
                except Exception:
                    pass
            
            # Load next track (filter out already sent)
            found = None
            attempts = 0
            while not found and queue and attempts < 20:
                nxt = queue.pop(0)
                if nxt.get("id") not in sent_ids:
                    found = await find_deezer_track(nxt["artist"], nxt["title"])
                    if found:
                        # Verify this ID hasn't been sent yet
                        if found.get("id") not in sent_ids:
                            break
                        else:
                            found = None
                attempts += 1
            
            if found:
                set_state_data(uid, station_queue=queue, current_track=found, sent_track_ids=list(sent_ids))
                # Get similar tracks based on the NEW current track
                similar = await lastfm_similar(found["artist"], found["title"], LASTFM_KEY, limit=15)
                if similar:
                    # Filter out already sent tracks
                    filtered_similar = [tr for tr in similar if tr.get("id") not in sent_ids and f"{tr['artist']} - {tr['title']}" not in [f"{t.get('artist', '')} - {t.get('title', '')}" for t in queue]]
                    queue.extend(filtered_similar)
                    set_state_data(uid, station_queue=queue, sent_track_ids=list(sent_ids))
            else:
                # Queue empty or exhausted, get more similar tracks based on current track
                similar = await lastfm_similar(artist, title, LASTFM_KEY, limit=15)
                if similar:
                    # Filter out already sent
                    filtered_similar = [tr for tr in similar if f"{tr['artist']} - {tr['title']}" not in [f"{t.get('artist', '')} - {t.get('title', '')}" for t in queue]]
                    queue = filtered_similar
                    
                    # Find next valid track
                    found = None
                    attempts = 0
                    while not found and queue and attempts < 20:
                        nxt = queue.pop(0)
                        dz_track = await find_deezer_track(nxt["artist"], nxt["title"])
                        if dz_track and dz_track.get("id") not in sent_ids:
                            found = dz_track
                        attempts += 1
                    
                    if found:
                        set_state_data(uid, station_queue=queue, current_track=found, sent_track_ids=list(sent_ids))
                        # Get similar for the NEW track
                        new_similar = await lastfm_similar(found["artist"], found["title"], LASTFM_KEY, limit=15)
                        if new_similar:
                            filtered_new = [tr for tr in new_similar if tr.get("id") not in sent_ids and f"{tr['artist']} - {tr['title']}" not in [f"{t.get('artist', '')} - {t.get('title', '')}" for t in queue]]
                            queue.extend(filtered_new)
                            set_state_data(uid, station_queue=queue, sent_track_ids=list(sent_ids))
    except asyncio.CancelledError:
        pass
 
 
# ─── Text message handler (FSM) ───────────────────────────────
 
@dp.message(F.text)
async def on_text(msg: Message):
    uid   = msg.from_user.id
    l     = lang(uid)
    state = get_state(uid)
    text  = msg.text.strip()
 
    if state == "search":
        await msg.answer(t(l, "searching"))
        tracks = await search_tracks(text, 30)
        if not tracks:
            return await msg.answer(t(l, "no_results"), reply_markup=MAIN_KB)
        set_state_data(uid, results=tracks, current_page=0)
        await msg.answer(
            f"🔍 *Results for:* _{text}_",
            reply_markup=search_results_kb(tracks, page=0)
        )
 
    elif state == "station":
        results = await search_tracks(text, 1)
        if not results:
            return await msg.answer(t(l, "no_results"))
        seed = results[0]
        set_state_data(uid, current_track=seed)
        set_state(uid, None)
        await _run_station(msg, uid, l, seed["artist"], seed["title"])
 
    elif state == "pl_new_name":
        pl_id = create_playlist(uid, text)
        set_state(uid, None)
        pls = get_playlists(uid)
        await msg.answer(t(l, "pl_created", name=text), reply_markup=playlists_kb(pls))
 
    elif state == "pl_rename":
        sd    = get_state_data(uid)
        pl_id = sd.get("rename_pl_id")
        if pl_id:
            rename_playlist(uid, pl_id, text)
        set_state(uid, None)
        pls = get_playlists(uid)
        await msg.answer(t(l, "pl_renamed", name=text), reply_markup=playlists_kb(pls))
 
    else:
        # No active state — show main menu
        await send_main(msg, uid)
 
 