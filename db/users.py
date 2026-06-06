import json
import os
from api.api import USERS_PATH

def _load() -> dict:
    os.makedirs("db", exist_ok=True)
    if not os.path.exists(USERS_PATH):
        return {}
    with open(USERS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data: dict):
    with open(USERS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_lang(user_id: int) -> str | None:
    return _load().get(str(user_id), {}).get("lang")


def set_lang(user_id: int, lang: str):
    data = _load()
    uid = str(user_id)
    if uid not in data:
        data[uid] = {}
    data[uid]["lang"] = lang
    _save(data)


def get_state(user_id: int) -> str | None:
    return _load().get(str(user_id), {}).get("state")


def set_state(user_id: int, state: str | None):
    data = _load()
    uid = str(user_id)
    if uid not in data:
        data[uid] = {}
    if state is None:
        data[uid].pop("state", None)
        data[uid].pop("state_data", None)
    else:
        data[uid]["state"] = state
    _save(data)


def get_state_data(user_id: int) -> dict:
    return _load().get(str(user_id), {}).get("state_data", {})


def set_state_data(user_id: int, **kwargs):
    data = _load()
    uid = str(user_id)
    if uid not in data:
        data[uid] = {}
    data[uid].setdefault("state_data", {}).update(kwargs)
    _save(data)
