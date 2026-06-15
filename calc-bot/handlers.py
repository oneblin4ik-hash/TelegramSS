"""Хендлеры диалога: сценарий калькулятора стройности."""

import logging
import re
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, Message

import keyboards as kb
import texts as t
from calc import calculate
from db import save_lead

logger = logging.getLogger(__name__)
router = Router()

IMAGES_DIR = Path(__file__).parent / "images"


# --- FSM ---

class Form(StatesGroup):
    name = State()
    age = State()
    height = State()
    weight = State()
    goal = State()
    activity = State()
    pain = State()
    contact = State()


# --- Утилита: отправка фото с мягким фолбэком, если файла нет ---

async def send_with_photo(message: Message, image_name: str, text: str, reply_markup=None):
    """Отправляет фото + подпись. Если файла нет или ошибка — шлёт только текст."""
    path = IMAGES_DIR / image_name
    if path.exists():
        try:
            await message.answer_photo(
                FSInputFile(path), caption=text, reply_markup=reply_markup
            )
            return
        except Exception as e:  # noqa: BLE001
            logger.warning("Не удалось отправить фото %s: %s", image_name, e)
    await message.answer(text, reply_markup=reply_markup)


def parse_number(raw: str):
    """Парсит число из текста (поддержка запятой). None, если не число."""
    cleaned = raw.strip().replace(",", ".")
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return None


# --- Шаг 0: /start (сброс) ---

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await send_with_photo(message, "welcome.png", t.WELCOME, reply_markup=kb.start_kb())


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(t.HELP)


# --- Шаг 1: имя ---

@router.callback_query(F.data == "calc_start")
async def on_calc_start(call: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer(t.ASK_NAME)
    await call.answer()


@router.message(Form.name, F.text)
async def on_name(message: Message, state: FSMContext):
    name = message.text.strip()
    # имя должно содержать хотя бы одну букву и быть разумной длины
    if not re.search(r"[A-Za-zА-Яа-яЁё]", name) or len(name) > 40:
        await message.answer(t.INVALID_NAME)
        return
    await state.update_data(name=name)
    await state.set_state(Form.age)
    await message.answer(t.ASK_AGE.format(name=name), reply_markup=kb.age_kb())


@router.message(Form.name)
async def on_name_invalid(message: Message):
    await message.answer(t.INVALID_NAME)


# --- Шаг 2: возраст ---

@router.callback_query(Form.age, F.data.startswith("age:"))
async def on_age(call: CallbackQuery, state: FSMContext):
    age = int(call.data.split(":", 1)[1])
    await state.update_data(age=age)
    await state.set_state(Form.height)
    await call.message.answer(t.ASK_HEIGHT)
    await call.answer()


# --- Шаг 3: рост ---

@router.message(Form.height, F.text)
async def on_height(message: Message, state: FSMContext):
    value = parse_number(message.text)
    if value is None or not (120 <= value <= 220):
        await message.answer(t.INVALID_HEIGHT)
        return
    await state.update_data(height=value)
    await state.set_state(Form.weight)
    await message.answer(t.ASK_WEIGHT)


@router.message(Form.height)
async def on_height_invalid(message: Message):
    await message.answer(t.INVALID_HEIGHT)


# --- Шаг 4: текущий вес ---

@router.message(Form.weight, F.text)
async def on_weight(message: Message, state: FSMContext):
    value = parse_number(message.text)
    if value is None or not (35 <= value <= 250):
        await message.answer(t.INVALID_WEIGHT)
        return
    await state.update_data(weight=value)
    await state.set_state(Form.goal)
    await message.answer(t.ASK_GOAL)


@router.message(Form.weight)
async def on_weight_invalid(message: Message):
    await message.answer(t.INVALID_WEIGHT)


# --- Шаг 5: желаемый вес ---

@router.message(Form.goal, F.text)
async def on_goal(message: Message, state: FSMContext):
    value = parse_number(message.text)
    if value is None or not (35 <= value <= 250):
        await message.answer(t.INVALID_GOAL)
        return
    data = await state.get_data()
    if value >= data["weight"]:
        # мягко предупреждаем, но продолжаем (покажем поддержание)
        await message.answer(t.GOAL_NOT_LESS)
    await state.update_data(goal=value)
    await state.set_state(Form.activity)
    await message.answer(t.ASK_ACTIVITY, reply_markup=kb.activity_kb())


@router.message(Form.goal)
async def on_goal_invalid(message: Message):
    await message.answer(t.INVALID_GOAL)


# --- Шаг 6: активность ---

@router.callback_query(Form.activity, F.data.startswith("act:"))
async def on_activity(call: CallbackQuery, state: FSMContext):
    activity = float(call.data.split(":", 1)[1])
    await state.update_data(activity=activity)
    await state.set_state(Form.pain)
    await call.message.answer(t.ASK_PAIN, reply_markup=kb.pain_kb())
    await call.answer()


# --- Шаг 7: болевой вопрос + Шаги 8/9/10/11: результат, разбор, совет, оффер ---

@router.callback_query(Form.pain, F.data.startswith("pain:"))
async def on_pain(call: CallbackQuery, state: FSMContext):
    pain = call.data.split(":", 1)[1]
    await state.update_data(pain=pain)
    await call.answer()

    data = await state.get_data()
    result = calculate(
        age=data["age"],
        height=data["height"],
        weight=data["weight"],
        goal=data["goal"],
        activity=data["activity"],
    )
    # сохраняем расчёт в FSM, чтобы переиспользовать при заявке
    await state.update_data(**{f"calc_{k}": v for k, v in result.items()})

    name = data["name"]
    goal = _fmt(data["goal"])

    # Шаг 8 — результат
    if result["weight_loss"]:
        text = t.RESULT.format(
            name=name,
            maintenance=result["maintenance"],
            loss_min=result["loss_min"],
            loss_max=result["loss_max"],
            protein_min=result["protein_min"],
            protein_max=result["protein_max"],
            goal=goal,
            weeks=result["weeks"],
        )
    else:
        text = t.RESULT_MAINTENANCE_ONLY.format(
            name=name,
            maintenance=result["maintenance"],
            protein_min=result["protein_min"],
            protein_max=result["protein_max"],
        )
    if result["safe_floor"]:
        text += t.SAFE_FLOOR_NOTE

    await send_with_photo(call.message, "results.png", text)

    # Шаг 9 — разбор «ошибки» по сегменту
    await call.message.answer(t.PAIN_BLOCKS[pain])

    # Шаг 10 — быстрый совет
    await call.message.answer(t.QUICK_TIP)

    # Шаг 11 — оффер
    await send_with_photo(call.message, "offer.png", t.OFFER, reply_markup=kb.offer_kb())


# --- Шаг 12: выбор оффера → запрос контакта ---

@router.callback_query(F.data.in_({"want_menu", "want_consult"}))
async def on_offer_choice(call: CallbackQuery, state: FSMContext):
    await state.update_data(request_type=call.data)
    await state.set_state(Form.contact)
    await call.answer()
    image = "consult.png" if call.data == "want_consult" else "offer.png"
    await send_with_photo(call.message, image, t.ASK_CONTACT)
    await call.message.answer(
        "👇 Жду твой контакт", reply_markup=kb.contact_kb()
    )


@router.message(Form.contact, F.contact)
async def on_contact_shared(message: Message, state: FSMContext):
    await _finish_lead(message, state, contact=message.contact.phone_number)


@router.message(Form.contact, F.text)
async def on_contact_text(message: Message, state: FSMContext):
    contact = message.text.strip()
    if len(contact) < 3:
        await message.answer("Напиши, пожалуйста, телефон или @username 🙂")
        return
    await _finish_lead(message, state, contact=contact)


@router.message(Form.contact)
async def on_contact_invalid(message: Message):
    await message.answer("Поделись номером кнопкой ниже или напиши контакт текстом 🙂")


# --- Завершение: сохранить, уведомить админа, ответить ---

async def _finish_lead(message: Message, state: FSMContext, contact: str):
    data = await state.get_data()
    user = message.from_user
    username = f"@{user.username}" if user.username else "—"

    request_type = data.get("request_type", "want_menu")
    request_label = "Личное меню на месяц 🍽" if request_type == "want_menu" else "Бесплатная консультация 💬"

    lead = {
        "user_id": user.id,
        "username": username,
        "name": data.get("name"),
        "age": data.get("age"),
        "height": data.get("height"),
        "weight": data.get("weight"),
        "goal": data.get("goal"),
        "activity": data.get("activity"),
        "pain": data.get("pain"),
        "maintenance": data.get("calc_maintenance"),
        "loss_min": data.get("calc_loss_min"),
        "loss_max": data.get("calc_loss_max"),
        "protein_min": data.get("calc_protein_min"),
        "protein_max": data.get("calc_protein_max"),
        "weeks": data.get("calc_weeks"),
        "request_type": request_type,
        "contact": contact,
    }

    # 1. Сохранить в SQLite
    created_at = "—"
    try:
        created_at = save_lead(lead)
    except Exception as e:  # noqa: BLE001
        logger.exception("Ошибка сохранения заявки в БД: %s", e)

    # 2. Уведомить админа
    try:
        await _notify_admin(message, lead, data, created_at)
    except Exception as e:  # noqa: BLE001
        logger.exception("Не удалось отправить уведомление админу: %s", e)

    # 3. Ответить пользователю
    name = data.get("name", "")
    if request_type == "want_menu":
        reply = t.THANKS_MENU.format(name=name)
    else:
        reply = t.THANKS_CONSULT.format(name=name)
    await message.answer(reply, reply_markup=kb.remove_kb())

    await state.clear()


async def _notify_admin(message: Message, lead: dict, data: dict, created_at: str):
    from config import ADMIN_ID  # локальный импорт, чтобы избежать циклов

    if not ADMIN_ID:
        logger.warning("ADMIN_ID не задан — уведомление не отправлено.")
        return

    loss_str = (
        f"{lead['loss_min']}–{lead['loss_max']} ккал"
        if data.get("calc_weight_loss")
        else "— (только поддержание)"
    )
    weeks = lead.get("weeks")
    weeks_str = f"~{weeks} недель" if weeks else "— (цель не на снижение)"
    request_label = "Личное меню на месяц 🍽" if lead["request_type"] == "want_menu" else "Бесплатная консультация 💬"

    text = t.ADMIN_LEAD.format(
        request_label=request_label,
        name=lead["name"],
        age=lead["age"],
        height=_fmt(lead["height"]),
        weight=_fmt(lead["weight"]),
        goal=_fmt(lead["goal"]),
        activity_label=kb.ACTIVITY_LABELS.get(str(lead["activity"]), lead["activity"]),
        pain_label=kb.PAIN_LABELS.get(lead["pain"], lead["pain"]),
        maintenance=lead["maintenance"],
        loss_str=loss_str,
        protein_min=lead["protein_min"],
        protein_max=lead["protein_max"],
        weeks_str=weeks_str,
        contact=lead["contact"],
        username=lead["username"],
        user_id=lead["user_id"],
        created_at=created_at,
    )
    await message.bot.send_message(ADMIN_ID, text)


def _fmt(value) -> str:
    """Красиво печатает число: 60 вместо 60.0."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


# --- Фолбэк: любое сообщение вне сценария ---

@router.message()
async def fallback(message: Message):
    await message.answer("Чтобы начать расчёт, нажми /start 🙂")
