# 🔥 Калькулятор стройности — Telegram-бот (Vercel)

Тёплый бот-лид-магнит для онлайн фитнес-тренера. За пару минут считает личную
норму калорий для похудения, делает короткий разбор «что мешало раньше», даёт
быстрый совет и предлагает выбор: личное меню на месяц или бесплатную консультацию.
Заявки приходят владельцу в личку (и пишутся в SQLite — best-effort).

Развёрнут как Python **serverless webhook** на Vercel.

## Структура

```
.
├── api/index.py      # serverless webhook-обработчик (точка входа Vercel)
├── bot/
│   ├── handlers.py   # сценарий диалога (FSM)
│   ├── keyboards.py  # клавиатуры и подписи
│   ├── texts.py      # все тексты
│   ├── calc.py       # формулы (BMR, коридор, белок, срок)
│   ├── db.py         # SQLite (best-effort на serverless)
│   ├── storage.py    # FSM-хранилище в /tmp (переживает «тёплые» вызовы)
│   ├── config.py     # чтение переменных окружения
│   └── images/       # welcome.png, results.png, offer.png, consult.png
├── run_polling.py    # локальный запуск (long-polling) для разработки
├── vercel.json
├── requirements.txt
└── .env.example
```

## Деплой на Vercel за 5 шагов

### 1. Подготовь нового бота
У [@BotFather](https://t.me/BotFather): `/newbot` → получи **BOT_TOKEN**.
Свой числовой **ADMIN_ID** узнай у [@userinfobot](https://t.me/userinfobot).
⚠️ Напиши своему боту `/start` хотя бы раз, иначе он не сможет писать тебе первым.

### 2. Импортируй репозиторий в Vercel
1. https://vercel.com/new → импортируй `oneblin4ik-hash/CalcPP`
2. **Framework Preset**: Other
3. Root Directory: оставь как есть

### 3. Задай Environment Variables
В настройках проекта на Vercel добавь:

| Имя         | Значение                       |
|-------------|--------------------------------|
| `BOT_TOKEN` | токен от @BotFather            |
| `ADMIN_ID`  | твой Telegram ID               |

### 4. Deploy
Нажми **Deploy**, дождись «Ready», скопируй домен проекта
(например, `calcpp.vercel.app`).

### 5. Установи webhook
Открой в браузере один раз:

```
https://<твой-проект>.vercel.app/setup
```

Должен прийти `{"ok": true, "result": true, ...}`. Готово — открывай бота
в Telegram и жми `/start`.

> Альтернатива шагу 5 — вручную:
> `curl "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook?url=https://<проект>.vercel.app/webhook"`

## Проверка

- `GET https://<проект>.vercel.app/` → «Калькулятор стройности жив 🌿»
- Webhook: `curl "https://api.telegram.org/bot<BOT_TOKEN>/getWebhookInfo"`

## Картинки

Положи изображения в `bot/images/` под именами `welcome.png`, `results.png`,
`offer.png`, `consult.png`. Если файла нет — бот не падает, шлёт текст без фото.
Файлы попадают в бандл функции (`includeFiles: "bot/**"`).

## Локальный запуск (необязательно)

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # впиши BOT_TOKEN и ADMIN_ID
python run_polling.py
```

## Важно про serverless

- **Состояние диалога** (FSM) хранится в `/tmp` (`bot/storage.py`). Внутри одного
  «тёплого» инстанса всё ок; на «холодном старте» может сброситься. Для продакшена
  при заметной нагрузке вынеси состояние в Upstash Redis / Vercel KV.
- **SQLite** на Vercel — best-effort (тоже `/tmp`). Надёжный канал заявок —
  личное сообщение владельцу (`ADMIN_ID`), оно приходит всегда.

## Формулы

- **BMR** (Миффлин–Сан Жеор, женщины): `10·вес + 6.25·рост − 5·возраст − 161`
- **Поддержание**: `BMR · коэффициент активности`
- **Коридор похудения**: 80–85 % от поддержания, безопасный пол **1200 ккал**
- **Белок**: `1.6–2.0 г` на кг текущего веса · **Срок**: темп `~0.5 кг/нед`

Калории округляются до десятков. Если цель ≥ текущего веса — показывается только
норма поддержания.
