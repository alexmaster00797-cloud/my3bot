from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton


def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎵 Создать песню"), KeyboardButton(text="⚙️ Настройки")],
            [KeyboardButton(text="🎧 Мои песни"), KeyboardButton(text="❓ Помощь")],
            [KeyboardButton(text="⬅️ Назад")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выбери действие…",
    )


def choices(kind: str):
    data = {
        "genre": [("🎤 Рэп", "Рэп"), ("🎧 Поп", "Поп"), ("🎸 Рок", "Рок"), ("💔 Лирика", "Лирика"), ("🌆 Шансон", "Шансон"), ("✨ Электроника", "Электроника")],
        "mood": [("❤️ Душевная", "Душевная"), ("🌧️ Грустная", "Грустная"), ("🔥 Мотивирующая", "Мотивирующая"), ("😊 Весёлая", "Весёлая"), ("🌙 Романтичная", "Романтичная"), ("⚡ Энергичная", "Энергичная")],
        "voice": [("Мужской", "Мужской"), ("Женский", "Женский"), ("Неважно", "Неважно")],
    }
    rows = [
        [InlineKeyboardButton(text=label, callback_data=f"set:{kind}:{value}")]
        for label, value in data[kind]
    ]
    rows.append([InlineKeyboardButton(text="⬅️ Назад к настройкам", callback_data="back:settings")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def settings_keyboard(p):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"Жанр: {p['genre']}", callback_data="edit:genre")],
        [InlineKeyboardButton(text=f"Настроение: {p['mood']}", callback_data="edit:mood")],
        [InlineKeyboardButton(text=f"Голос: {p['voice']}", callback_data="edit:voice")],
        [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="back:menu")],
    ])
