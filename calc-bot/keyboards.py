"""Клавиатуры и человекочитаемые подписи для значений-ключей."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

# --- Справочники подписей (нужны и для расчёта, и для уведомления админу) ---

AGE_OPTIONS = [
    ("18–25", 21),
    ("26–35", 30),
    ("36–45", 40),
    ("46–55", 50),
    ("55+", 60),
]

ACTIVITY_OPTIONS = [
    ("🪑 Почти не двигаюсь (сидячая работа)", 1.2),
    ("🚶 Лёгкая активность (1–3 трен/нед)", 1.375),
    ("🏃 Средняя (3–5 трен/нед)", 1.55),
    ("🔥 Высокая (6–7 трен/нед)", 1.725),
]

PAIN_OPTIONS = [
    ("😩 Постоянные срывы", "sryvy"),
    ("⏰ Нет времени готовить", "net_vremeni"),
    ("📉 Не вижу результата", "net_rezultata"),
    ("🍩 Всё время хочется есть", "golod"),
    ("🤷 Не знаю, что есть", "ne_znayu"),
]

# Подписи активности по коэффициенту (для уведомления админу)
ACTIVITY_LABELS = {str(coef): label for label, coef in ACTIVITY_OPTIONS}
# Подписи боли по ключу сегмента
PAIN_LABELS = {key: label for label, key in PAIN_OPTIONS}


def start_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔥 Посчитать мою норму", callback_data="calc_start")]
        ]
    )


def age_kb() -> InlineKeyboardMarkup:
    """Кнопки возраста в один ряд."""
    row = [
        InlineKeyboardButton(text=label, callback_data=f"age:{value}")
        for label, value in AGE_OPTIONS
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row])


def activity_kb() -> InlineKeyboardMarkup:
    """Кнопки активности — по одной в строке."""
    rows = [
        [InlineKeyboardButton(text=label, callback_data=f"act:{coef}")]
        for label, coef in ACTIVITY_OPTIONS
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def pain_kb() -> InlineKeyboardMarkup:
    """Кнопки болевого вопроса — по одной в строке."""
    rows = [
        [InlineKeyboardButton(text=label, callback_data=f"pain:{key}")]
        for label, key in PAIN_OPTIONS
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def offer_kb() -> InlineKeyboardMarkup:
    """Две кнопки оффера — по одной в строке."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🍽 Хочу личное меню на месяц", callback_data="want_menu")],
            [InlineKeyboardButton(text="💬 Сначала бесплатная консультация", callback_data="want_consult")],
        ]
    )


def contact_kb() -> ReplyKeyboardMarkup:
    """Reply-клавиатура с запросом номера телефона."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Поделиться номером", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Поделись номером или напиши контакт…",
    )


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()
