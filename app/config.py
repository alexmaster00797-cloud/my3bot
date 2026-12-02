import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    port: int = int(os.getenv("PORT", "10000"))
    music_api_url: str = os.getenv("MUSIC_API_URL", "").rstrip("/")
    music_api_key: str = os.getenv("MUSIC_API_KEY", "")
    max_text_length: int = int(os.getenv("MAX_TEXT_LENGTH", "3000"))

settings = Settings()
if not settings.bot_token:
    raise RuntimeError("BOT_TOKEN is missing. Set it in Render Environment.")
