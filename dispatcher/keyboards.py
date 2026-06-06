from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# ─── Genres ───────────────────────────────────────────────────

GENRES = {
    "🎤 Hip-Hop / Rap": {
        "🇺🇸 US Rap":  "us rap",
        "🇷🇺 RU Rap":  "ru rap",
        "🇫🇷 FR Rap":  "french rap",
        "🔥 Trap":      "trap",
        "🎙 Drill":     "drill",
    },
    "🎸 Rock": {
        "🤘 Classic Rock": "classic rock",
        "💀 Metal":        "metal",
        "🌊 Indie":        "indie rock",
        "🖤 Alternative":  "alternative rock",
    },
    "🎹 Electronic": {
        "🏖 House":     "house",
        "🌀 Techno":    "techno",
        "💎 EDM":       "edm",
        "🎶 Lo-Fi":     "lofi",
    },
    "🎷 Other": {
        "☀️ Pop":    "pop",
        "🎻 R&B":    "rnb",
        "🌿 Jazz":   "jazz",
        "🎺 Soul":   "soul",
    },
}

# ─── Helpers ──────────────────────────────────────────────────

def kb(*rows: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    """Build InlineKeyboardMarkup from rows of (text, callback_data) tuples."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t, callback_data=d) for t, d in row]
            for row in rows
        ]
    )


def back_btn(target: str = "main") -> list[tuple[str, str]]:
    return [("← Back", f"go:{target}")]


# ─── Language selection ───────────────────────────────────────

LANG_KB = kb(
    [("🇺🇦 Ukrainian", "lang:uk"), ("🇷🇺 Russian",  "lang:ru")],
    [("🇬🇧 English",   "lang:en"), ("🇵🇱 Polish",   "lang:pl")],
)

LANG_NAMES = {"en": "English", "uk": "Ukrainian", "ru": "Russian", "pl": "Polish"}

# ─── Main menu ────────────────────────────────────────────────

MAIN_KB = kb(
    [("🔍 Search",    "go:search"),  ("📋 Playlists", "go:playlists")],
    [("🎸 Genres",    "go:genres"),  ("🏆 Charts",    "go:charts")],
    [("⚙️ Settings",  "go:settings")],
)

# ─── Search results ───────────────────────────────────────────

def search_results_kb(tracks: list[dict], page: int = 0, page_size: int = 6) -> InlineKeyboardMarkup:
    """Create keyboard with paginated search results."""
    start = page * page_size
    end = start + page_size
    page_tracks = tracks[start:end]
    
    rows = []
    for t in page_tracks:
        label = f"🎵 {t['artist']} — {t['title']}"[:50]
        rows.append([InlineKeyboardButton(text=label, callback_data=f"track:{t['id']}")])
    
    # Pagination buttons
    pagination_row = []
    if page > 0:
        pagination_row.append(InlineKeyboardButton(text="← Previous", callback_data=f"page:{page-1}"))
    
    total_pages = (len(tracks) + page_size - 1) // page_size
    page_info = f"{page + 1}/{total_pages}"
    pagination_row.append(InlineKeyboardButton(text=page_info, callback_data="noop"))
    
    if end < len(tracks):
        pagination_row.append(InlineKeyboardButton(text="Next →", callback_data=f"page:{page+1}"))
    
    if pagination_row:
        rows.append(pagination_row)
    
    rows.append([InlineKeyboardButton(text="← Back", callback_data="go:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)



def track_actions_kb(track_id: str, user_playlists: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="📻 Start station", callback_data=f"station_start:{track_id}")],
    ]
    if user_playlists:
        rows.append([InlineKeyboardButton(text="➕ Add to playlist →", callback_data=f"addto:{track_id}")])
    rows.append([InlineKeyboardButton(text="← Search results", callback_data="go:search_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def add_to_playlist_kb(track_id: str, playlists: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for pl in playlists:
        rows.append([InlineKeyboardButton(
            text=f"📋 {pl['name']} ({len(pl['tracks'])} tracks)",
            callback_data=f"pl_add:{pl['id']}:{track_id}"
        )])
    rows.append([InlineKeyboardButton(text="← Back", callback_data=f"pl_back:{track_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─── Playlists ────────────────────────────────────────────────

def playlists_kb(playlists: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for pl in playlists:
        cnt = len(pl["tracks"])
        rows.append([InlineKeyboardButton(
            text=f"📋 {pl['name']}  ({cnt})",
            callback_data=f"pl_open:{pl['id']}"
        )])
    rows.append([InlineKeyboardButton(text="➕ New playlist", callback_data="pl_new")])
    rows.append([InlineKeyboardButton(text="← Back", callback_data="go:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def playlist_detail_kb(pl_id: str, tracks: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for t in tracks[:10]:
        rows.append([InlineKeyboardButton(
            text=f"🎵 {t['title']}",
            callback_data=f"pl_track:{pl_id}:{t['track_id']}"
        )])
    rows += [
        [
            InlineKeyboardButton(text="▶️ Play all", callback_data=f"pl_play:{pl_id}"),
            InlineKeyboardButton(text="📤 Share", callback_data=f"pl_share:{pl_id}"),
        ],
        [
            InlineKeyboardButton(text="✏️ Rename", callback_data=f"pl_rename:{pl_id}"),
            InlineKeyboardButton(text="🗑 Delete", callback_data=f"pl_delete:{pl_id}"),
        ],
        [InlineKeyboardButton(text="← Playlists", callback_data="go:playlists")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def playlist_track_kb(pl_id: str, track_id: str) -> InlineKeyboardMarkup:
    return kb(
        [("▶️ Send track", f"send:{track_id}"), ("🗑 Remove", f"pl_remove:{pl_id}:{track_id}")],
        [("← Back", f"pl_open:{pl_id}")],
    )


# ─── Station ──────────────────────────────────────────────────

def station_kb(track_id: str = "") -> InlineKeyboardMarkup:
    return kb(
        [("⏹ Stop station", "station_stop")],
    )

def genres_kb() -> InlineKeyboardMarkup:
    rows = []
    for genre in GENRES:
        rows.append([InlineKeyboardButton(text=genre, callback_data=f"genre_cat:{genre}")])
    rows.append([InlineKeyboardButton(text="← Back", callback_data="go:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def subgenres_kb(genre_cat: str) -> InlineKeyboardMarkup:
    subs = GENRES.get(genre_cat, {})
    rows = []
    row = []
    for name, query in subs.items():
        row.append(InlineKeyboardButton(text=name, callback_data=f"genre_search:{query}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="← Genres", callback_data="go:genres")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─── Charts ───────────────────────────────────────────────────

def charts_kb(tracks: list[dict], page: int = 0, page_size: int = 6) -> InlineKeyboardMarkup:
    """Create keyboard with paginated charts."""
    start = page * page_size
    end = start + page_size
    page_tracks = tracks[start:end]
    
    rows = []
    for t in page_tracks:
        label = f"#{t['pos']} {t['artist']} — {t['title']}"[:52]
        rows.append([InlineKeyboardButton(text=label, callback_data=f"track:{t['id']}")])
    
    # Pagination buttons
    pagination_row = []
    if page > 0:
        pagination_row.append(InlineKeyboardButton(text="← Previous", callback_data=f"chart_page:{page-1}"))
    
    total_pages = (len(tracks) + page_size - 1) // page_size
    page_info = f"{page + 1}/{total_pages}"
    pagination_row.append(InlineKeyboardButton(text=page_info, callback_data="noop"))
    
    if end < len(tracks):
        pagination_row.append(InlineKeyboardButton(text="Next →", callback_data=f"chart_page:{page+1}"))
    
    if pagination_row:
        rows.append(pagination_row)
    
    rows.append([InlineKeyboardButton(text="← Back", callback_data="go:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─── Settings ─────────────────────────────────────────────────

def settings_kb(lang: str) -> InlineKeyboardMarkup:
    return kb(
        [(f"🌐 Language: {LANG_NAMES.get(lang,'?')}", "change_lang")],
        [("← Back", "go:main")],
    )
