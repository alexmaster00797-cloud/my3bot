import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from fastapi import FastAPI

from app.config import settings
from app.handlers import router
from app.music import MusicGenerator

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("riftune")

bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
dp.include_router(router)
dp["music_generator"] = MusicGenerator(settings)
polling_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global polling_task
    await bot.delete_webhook(drop_pending_updates=True)
    polling_task = asyncio.create_task(dp.start_polling(bot))
    log.info("RifTune polling started")
    yield
    if polling_task:
        polling_task.cancel()
        try:
            await polling_task
        except asyncio.CancelledError:
            pass
    await bot.session.close()


app = FastAPI(title="RifTune", lifespan=lifespan)


@app.get("/")
@app.get("/health")
@app.get("/ping")
async def health():
    return {"ok": True, "service": "RifTune"}


if __name__ == "__main__":
    # Pass the app object directly so this module is not imported a second time.
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
