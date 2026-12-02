import asyncio
import uuid
from pathlib import Path
from urllib.parse import urlparse

import httpx


class MusicNotConfigured(Exception):
    pass


class MusicGenerator:
    """fal.ai ACE-Step lyrics-to-audio adapter."""

    MODEL = "fal-ai/ace-step"
    QUEUE_URL = f"https://queue.fal.run/{MODEL}"

    def __init__(self, settings):
        self.api_key = settings.fal_api_key

    async def generate(self, lyrics: str, options: dict):
        if not self.api_key:
            raise MusicNotConfigured(
                "Не настроен FAL_KEY. Добавь API-ключ fal.ai в Environment на Render."
            )

        genre_tags = {
            "Рэп": "hip hop, rap, rhythmic vocals",
            "Поп": "pop, catchy melody, pop vocals",
            "Рок": "rock, electric guitar, powerful vocals",
            "Лирика": "soft pop, ballad, emotional vocals",
            "Шансон": "russian chanson, acoustic guitar, expressive vocals",
            "Электроника": "electronic pop, synths, dance beat, vocals",
        }
        mood_tags = {
            "Душевная": "warm, soulful, heartfelt",
            "Грустная": "sad, melancholic, minor key",
            "Мотивирующая": "uplifting, inspirational, powerful",
            "Весёлая": "happy, cheerful, upbeat",
            "Романтичная": "romantic, tender, dreamy",
            "Энергичная": "energetic, intense, driving rhythm",
        }
        voice_tags = {
            "Мужской": "male lead singer",
            "Женский": "female lead singer",
            "Неважно": "lead vocals",
        }
        tags = ", ".join([
            genre_tags.get(options.get("genre"), "pop"),
            mood_tags.get(options.get("mood"), "emotional"),
            voice_tags.get(options.get("voice"), "lead vocals"),
            "full song arrangement, clear sung vocals",
        ])

        headers = {"Authorization": f"Key {self.api_key}"}
        payload = {
            "tags": tags,
            "lyrics": lyrics,
            "duration": 120,
            "number_of_steps": 27,
            "enable_safety_checker": True,
        }

        timeout = httpx.Timeout(connect=30, read=180, write=60, pool=30)
        async with httpx.AsyncClient(timeout=timeout) as client:
            submit = await client.post(self.QUEUE_URL, json=payload, headers=headers)
            submit.raise_for_status()
            request_id = submit.json().get("request_id")
            if not request_id:
                raise RuntimeError("fal.ai не вернул request_id")

            status_url = f"{self.QUEUE_URL}/requests/{request_id}/status"
            result_url = f"{self.QUEUE_URL}/requests/{request_id}"
            result = None

            for _ in range(180):
                await asyncio.sleep(5)
                response = await client.get(status_url, headers=headers)
                response.raise_for_status()
                status = response.json().get("status")
                if status == "COMPLETED":
                    result_response = await client.get(result_url, headers=headers)
                    result_response.raise_for_status()
                    result = result_response.json()
                    break
                if status in ("FAILED", "CANCELLED"):
                    raise RuntimeError(f"fal.ai завершил генерацию со статусом {status}")

            if not result:
                raise TimeoutError("Генерация не завершилась за 15 минут")

            audio_url = (result.get("audio") or {}).get("url")
            if not audio_url:
                raise RuntimeError("fal.ai не вернул ссылку на аудио")

            audio_path = await self._download(client, audio_url)
            return audio_path, "RifTune"

    async def _download(self, client, url):
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Некорректная ссылка на аудио от генератора")
        response = await client.get(url, timeout=180)
        response.raise_for_status()
        if len(response.content) > 49 * 1024 * 1024:
            raise ValueError("Аудиофайл больше допустимого лимита для Telegram")
        path = Path("/tmp") / f"riftune_{uuid.uuid4().hex}.wav"
        path.write_bytes(response.content)
        return path
