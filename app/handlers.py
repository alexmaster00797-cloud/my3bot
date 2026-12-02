import logging
from pathlib import Path

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, FSInputFile

from app.config import settings
from app.keyboards import main_menu, choices, settings_keyboard
from app.state import prefs, set_pref, add_recent, recent
from app.music import MusicNotConfigured

log = logging.getLogger("riftune.handlers")
router = Router()
semaphore = __import__("asyncio").Semaphore(2)

class SongFlow(StatesGroup):
    lyrics = State()

@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🎵 <b>Добро пожаловать в RifTune!</b>\n\n"
        "Здесь твои слова превращаются в песни. ❤️\n\n"
        "✍️ Отправь свой текст или идею песни.\n"
        "🎤 Выбери голос, стиль и настроение.\n"
        "🎧 Получи готовую музыку прямо здесь!\n\n"
        "<b>Твоя история — твои слова — твой хит!</b> 🔥",
        reply_markup=main_menu()
    )

@router.message(Command("help"))
@router.message(F.text == "❓ Помощь")
async def help_cmd(message: Message):
    await message.answer("🎶 <b>Как пользоваться</b>\n1. Нажми «Создать песню».\n2. Настрой жанр, настроение и голос.\n3. Отправь текст или идею.\n4. Дождись аудио.\n\n/settings — настройки.", reply_markup=main_menu())

@router.message(Command("settings"))
@router.message(F.text == "⚙️ Настройки")
async def settings_cmd(message: Message):
    await message.answer("⚙️ <b>Настройки музыки</b>", reply_markup=settings_keyboard(prefs(message.from_user.id)))

@router.callback_query(F.data.startswith("edit:"))
async def edit_pref(call: CallbackQuery):
    kind = call.data.split(":")[1]
    await call.message.edit_text("Выбери значение:", reply_markup=choices(kind))
    await call.answer()

@router.callback_query(F.data.startswith("set:"))
async def set_choice(call: CallbackQuery):
    _, kind, value = call.data.split(":", 2)
    if kind in ("genre", "mood", "voice"):
        set_pref(call.from_user.id, kind, value)
        await call.message.edit_text(f"✅ {kind.capitalize()} сохранён: <b>{value}</b>")
    await call.answer("Сохранено")

@router.message(F.text == "🎵 Создать песню")
async def create(message: Message, state: FSMContext):
    await state.set_state(SongFlow.lyrics)
    p = prefs(message.from_user.id)
    await message.answer(
        f"✍️ Пришли текст песни или опиши идею.\n\n"
        f"Сейчас: {p['genre']} · {p['mood']} · голос: {p['voice']}\n"
        f"Лимит текста: {settings.max_text_length} символов."
    )

@router.message(SongFlow.lyrics, F.text)
async def receive_text(message: Message, state: FSMContext, music_generator):
    lyrics = message.text.strip()
    if not 3 <= len(lyrics) <= settings.max_text_length:
        await message.answer(f"Текст должен содержать от 3 до {settings.max_text_length} символов.")
        return
    await state.clear()
    status = await message.answer("🎼 Принял! Ставлю задачу в очередь…")
    async with semaphore:
        try:
            await status.edit_text("🎼 Создаю песню. Это может занять несколько минут…")
            path, title = await music_generator.generate(lyrics, prefs(message.from_user.id))
            await message.answer_audio(FSInputFile(path, filename="RifTune.mp3"), title=title[:64], caption="🎵 Твоя песня готова!")
            add_recent(message.from_user.id, title)
            Path(path).unlink(missing_ok=True)
            await status.delete()
        except MusicNotConfigured as exc:
            await status.edit_text("⚙️ " + str(exc))
        except Exception:
            log.exception("Music generation failed")
            await status.edit_text("❌ Не удалось создать песню. Попробуй позже.")

@router.message(F.text == "🎧 Мои песни")
async def my_songs(message: Message):
    items = recent(message.from_user.id)
    await message.answer("🎧 <b>Последние песни</b>\n" + ("\n".join(f"• {x}" for x in items) if items else "Пока здесь пусто."))

@router.message()
async def fallback(message: Message):
    await message.answer("Выбери действие в меню или нажми /start.", reply_markup=main_menu())
