# 🌸 Telegram-бот «Женский Коуч: от хаоса к системе»

Автоматизированный помощник в Telegram, который помогает перейти от состояния
«хаос, вина, усталость» к системе управления временем по **матрице Эйзенхауэра**.
Бот ведёт мягкий коуч-диалог, помогает классифицировать задачи, напоминает об
утреннем планировании и вечерней рефлексии, присылает еженедельную аналитику.

> Реализация по ТЗ v1.0 с двумя изменениями:
> - AI-интеграция: **Google Gemini API** (вместо ChatGPT/OpenAI)
> - База данных: **PostgreSQL** (вместо SQLite)

## ✨ Возможности

- **Приветствие и регистрация** (`/start`) — знакомство, сохранение пользователя.
- **Управление задачами** — `/add`, `/tasks`, `/done` с приоритетами по матрице Эйзенхауэра (инлайн-кнопки).
- **Коуч-диалог на Gemini** — любое свободное сообщение обрабатывается с системным промптом женского психолога-коуча и учитывает список активных задач + историю диалога.
- **Ежедневные ритуалы** — утреннее планирование (08:00) и вечерняя рефлексия (21:00) по локальному времени пользователя.
- **Еженедельная аналитика** — по воскресеньям: количество выполненных задач, распределение по приоритетам, средняя оценка настроения.
- **Мотивация** — `/motivate` или фраза «подбодри»; поддержка при низкой активности.
- **Безопасность** — токены в переменных окружения, параметризованные SQL-запросы, опциональный whitelist `user_id`.
- **Админ-панель** (`/admin`) — просмотр всех пользователей, статистика (новые пользователи за день/неделю/месяц, выполненные задачи, использование ИИ), блокировка/разблокировка пользователей.

## 🧱 Технический стек

| Компонент | Технология |
|-----------|------------|
| Язык | Python 3.10+ |
| Фреймворк бота | aiogram 3.x (асинхронный) |
| AI | Google Gemini API (`google-genai`) |
| База данных | PostgreSQL (`asyncpg`) |
| Планировщик | APScheduler |

## 📁 Структура проекта

```
coach_bot/
├── bot.py                 # точка входа
├── config.py              # конфигурация из .env
├── constants.py           # приоритеты матрицы Эйзенхауэра
├── prompts.py             # системный промпт для Gemini
├── keyboards.py           # инлайн-клавиатуры
├── state.py               # in-memory состояние рефлексий
├── requirements.txt
├── .env.example
├── db/                    # слой данных
│   ├── database.py        # пул подключений + схема
│   ├── users.py
│   ├── tasks.py
│   ├── reflections.py
│   ├── messages.py
│   └── ai_usage.py        # учёт использования ИИ
├── services/
│   └── gemini.py          # интеграция с Gemini API
├── handlers/
│   ├── middleware.py      # контроль доступа + блокировка
│   ├── commands.py        # /start /add /tasks /done /motivate /help
│   ├── admin.py           # админ-панель: /admin /users /stats /block /unblock
│   └── chat.py            # свободный коуч-диалог
└── scheduler/
    └── jobs.py            # утренние/вечерние/недельные рассылки
```

## 🚀 Установка и запуск

### 1. Клонировать и создать окружение
```bash
cd coach_bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Поднять PostgreSQL
```bash
# пример через Docker
docker run --name coach-pg -e POSTGRES_USER=coach -e POSTGRES_PASSWORD=coach \
  -e POSTGRES_DB=coach_bot -p 5432:5432 -d postgres:16
```
Схема таблиц создаётся автоматически при первом запуске.

### 3. Настроить переменные окружения
```bash
cp .env.example .env
# заполните BOT_TOKEN, GEMINI_API_KEY, DATABASE_URL
```
- `BOT_TOKEN` — получить у [@BotFather](https://t.me/BotFather).
- `GEMINI_API_KEY` — получить в [Google AI Studio](https://aistudio.google.com/apikey).
- `DATABASE_URL` — например `postgresql://coach:coach@localhost:5432/coach_bot`.

### 4. Запустить
```bash
python bot.py
```

## ⚙️ Настройки (.env)

| Переменная | Назначение | По умолчанию |
|------------|-----------|--------------|
| `GEMINI_MODEL` | модель Gemini | `gemini-1.5-flash` |
| `GEMINI_MAX_REPLY_CHARS` | макс. длина ответа Gemini (символов) | `300` |
| `DEFAULT_TIMEZONE` | часовой пояс по умолчанию | `Europe/Moscow` |
| `MORNING_HOUR` | час утренней рассылки | `8` |
| `EVENING_HOUR` | час вечерней рефлексии | `21` |
| `WEEKLY_HOUR` | час недельного отчёта (вс) | `18` |
| `INACTIVITY_DAYS` | дней без задач до напоминания | `2` |
| `MAX_HISTORY_MESSAGES` | глубина истории для контекста | `5` |
| `ALLOWED_USER_IDS` | whitelist user_id через запятую | (пусто = все) |
| `ADMIN_USER_IDS` | ID администраторов (доступ к `/admin`) через запятую | (пусто = нет) |

## 🖥️ Запуск как сервис (systemd)

`/etc/systemd/system/coach-bot.service`:
```ini
[Unit]
Description=Coach Telegram Bot
After=network.target postgresql.service

[Service]
WorkingDirectory=/opt/coach_bot
ExecStart=/opt/coach_bot/.venv/bin/python bot.py
Restart=always
RestartSec=5
EnvironmentFile=/opt/coach_bot/.env

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable --now coach-bot
```

## 📝 Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Приветствие, регистрация |
| `/add <текст>` | Добавить задачу (бот уточнит приоритет) |
| `/tasks` | Показать активные задачи с ID |
| `/done <ID>` | Отметить задачу выполненной |
| `/motivate` | Мотивационное сообщение |
| `/help` | Справка |
| `/admin` | Админ-панель (только для `ADMIN_USER_IDS`) |
| `/users` | Список всех пользователей (админ) |
| `/stats` | Статистика: пользователи, задачи, ИИ (админ) |
| `/block <ID>` | Заблокировать пользователя (админ) |
| `/unblock <ID>` | Разблокировать пользователя (админ) |

## 🔒 Примечания

- Системный промпт жёстко задан в `prompts.py` и не изменяется пользователем.
- История диалога ограничена последними сообщениями (`MAX_HISTORY_MESSAGES`) для экономии токенов.
- Длина ответов Gemini ограничена (`GEMINI_MAX_REPLY_CHARS`, по умолчанию 300 символов): инструкция в промпте + жёсткий лимит `max_output_tokens` + аккуратная обрезка по границе предложения.
- Ответы обёрнуты в повторные попытки при сбоях Gemini API.
- Ежечасный «тик» планировщика корректно рассылает ритуалы по локальному времени каждого пользователя.
