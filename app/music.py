import asyncio
import uuid
from pathlib import Path
from urllib.parse import urlparse

import httpx

class MusicNotConfigured(Exception):
    pass

class MusicGenerator:
    """
    Generic adapter, not tied to a provider. Configure a service that implements:
      POST /generate JSON {lyrics, prompt, genre, mood, voice, format}
      response either {audio_url, title} or {task_id}
      GET /status/{task_id} -> {status: completed, audio_url, title}
    Adapt this file to the provider's official API before enabling generation.
    """
    def __init__(self, settings):
        self.base = settings.music_api_url
        self.key = settings.music_api_key

    async def generate(self, lyrics: str, options: dict):
        if not self.base:
            raise MusicNotConfigured("Музыкальный движок пока не подключён. Администратор должен настроить API генератора.")
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        payload = {
            "lyrics": lyrics, "prompt": lyrics,
            "genre": options["genre"], "mood": options["mood"],
            "voice": options["voice"], "format": "mp3"
        }
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(f"{self.base}/generate", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            if data.get("audio_url"):
                return await self._download(client, data["audio_url"]), data.get("title", "RifTune")
            task_id = data.get("task_id")
            if not task_id:
                raise RuntimeError("Неподдерживаемый ответ музыкального API")
            for _ in range(90):
                await asyncio.sleep(10)
                r = await client.get(f"{self.base}/status/{task_id}", headers=headers)
                r.raise_for_status()
                result = r.json()
                if result.get("status") == "failed":
                    raise RuntimeError(result.get("error", "Генерация не удалась"))
                if result.get("status") == "completed" and result.get("audio_url"):
                    return await self._download(client, result["audio_url"]), result.get("title", "RifTune")
            raise TimeoutError("Генератор не завершил задачу за 15 минут")

    async def _download(self, client, url):
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise ValueError("Ссылка на аудио должна использовать HTTPS")
        response = await client.get(url, timeout=180)
        response.raise_for_status()
        if len(response.content) > 49 * 1024 * 1024:
            raise ValueError("Аудиофайл больше допустимого лимита для отправки ботом")
        path = Path("/tmp") / f"riftune_{uuid.uuid4().hex}.mp3"
        path.write_bytes(response.content)
        return path
