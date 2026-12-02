DEFAULTS = {"genre": "Поп", "mood": "Душевная", "voice": "Неважно"}
PREFERENCES = {}
RECENT = {}

def prefs(user_id: int):
    return PREFERENCES.setdefault(user_id, DEFAULTS.copy())

def set_pref(user_id: int, key: str, value: str):
    prefs(user_id)[key] = value

def add_recent(user_id: int, title: str):
    RECENT.setdefault(user_id, []).insert(0, title)
    RECENT[user_id] = RECENT[user_id][:10]

def recent(user_id: int):
    return RECENT.get(user_id, [])
