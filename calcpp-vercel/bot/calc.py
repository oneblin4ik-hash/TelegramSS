"""Расчёт калорий, белка и сроков. Чистые функции, без побочных эффектов."""


def round10(value: float) -> int:
    """Округление до ближайшего десятка — «для красоты»."""
    return int(round(value / 10.0) * 10)


def calculate(*, age: int, height: float, weight: float, goal: float, activity: float) -> dict:
    """Возвращает словарь с рассчитанными показателями.

    BMR — формула Миффлина-Сан Жеора для женщин.
    """
    # 1. BMR
    bmr = 10 * weight + 6.25 * height - 5 * age - 161

    # 2. Поддержание (округляем до десятков)
    maintenance = round10(bmr * activity)

    # 3. Коридор похудения: дефицит 15–20%
    loss_max = round10(maintenance * 0.85)
    loss_min = round10(maintenance * 0.80)

    safe_floor = False
    if loss_min < 1200:
        loss_min = 1200
        safe_floor = True

    # 4. Белок (1.6–2.0 г на кг текущего веса)
    protein_min = round(1.6 * weight)
    protein_max = round(2.0 * weight)

    # 5. Срок при темпе ~0.5 кг/нед. Если цель не на снижение — не считаем.
    if goal >= weight:
        weeks = None
        weight_loss = False
    else:
        weeks = max(1, round((weight - goal) / 0.5))
        weight_loss = True

    return {
        "bmr": round(bmr),
        "maintenance": maintenance,
        "loss_min": loss_min,
        "loss_max": loss_max,
        "safe_floor": safe_floor,
        "protein_min": protein_min,
        "protein_max": protein_max,
        "weeks": weeks,
        "weight_loss": weight_loss,
    }
