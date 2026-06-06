import os
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN     = os.environ["BOT_TOKEN"]
LASTFM_KEY    = os.environ.get("LASTFM_API_KEY", "")

USERS_PATH = "db/users.json"
DB_PATH = "db/playlists.json"

DEEZER_BASE = "https://api.deezer.com"
LASTFM_BASE = "http://ws.audioscrobbler.com/2.0/"
DOWNLOADS_DIR = "downloads"

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
dp  = Dispatcher()