<div align="center">

<img src="src/assets/banner.png" alt="BlaZe Self" width="640">

# 📲 BlaZe Self

**Практический проект для управления Telegram-каналом.**

Публикации, заявки на вступление и основные инструменты в одном боте.

[![CI](https://github.com/blazevx-self/BlaZe-Self-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/blazevx-self/BlaZe-Self-bot/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.14-0d1117?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-0d1117)

</div>

---

## ✨ Возможности

- Подключение одного канала, создателем которого является пользователь.
- Публикация текста, фото, видео, документов, аудио, голосовых и видеосообщений, а также опросов.
- Предпросмотр поста, необязательная кнопка со ссылкой и публикация с уведомлением или без него.
- Закрепление, изменение или удаление последнего поста, опубликованного через бота.
- Получение ссылки-приглашения и обработка новых заявок на вступление.
- Просмотр описания канала, числа подписчиков и заявок в меню.

Управление последним постом доступно в течение 24 часов и до перезапуска бота. Изменить можно текст или подпись к медиа; опросы и видеосообщения не редактируются. Кнопка «Ссылка» создаёт новую основную ссылку-приглашение, отзывая предыдущую.

## 🚀 Запуск с Docker Compose

Понадобятся Docker с Compose, токен от [@BotFather](https://t.me/BotFather) и Telegram ID администратора бота для уведомлений об ошибках.

```bash
git clone https://github.com/blazevx-self/BlaZe-Self-bot.git
cd BlaZe-Self-bot
cp .env.example .env
```

Заполни `.env`: укажи токен, ID администратора, данные PostgreSQL и pgAdmin. Затем запусти:

```bash
docker compose up -d --build
```

В Compose используются PostgreSQL, pgAdmin, сервис миграций и бот. pgAdmin доступен на `http://127.0.0.1:5050` на машине, где запущен Docker. Логи приложения находятся в `./logs`.

Открой бота в Telegram, отправь `/start` и подключи свой канал, назначив бота администратором с необходимыми правами. Для справки используй `/help`.

## 🔑 Переменные окружения

| Переменная | Назначение |
| --- | --- |
| `BOT_TOKEN` | Токен Telegram-бота |
| `ADMIN_ID` | Telegram ID получателя уведомлений об ошибках |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Учётные данные и имя базы PostgreSQL |
| `DATABASE_URL` | Адрес подключения SQLAlchemy к PostgreSQL через `asyncpg` |
| `PGADMIN_EMAIL`, `PGADMIN_PASSWORD` | Учётные данные pgAdmin |
| `POSTGRES_CONTAINER_NAME`, `PGADMIN_CONTAINER_NAME`, `BOT_CONTAINER_NAME` | Необязательные имена контейнеров |

Для Docker в примере `.env` указан хост базы `postgres`. При запуске вне Docker замени его на адрес своего сервера PostgreSQL, например `localhost`. Не публикуй заполненный `.env`.

## 🖥 Локальный запуск

Нужны Python 3.14 и работающий PostgreSQL. Создай `.env` на основе `.env.example` и настрой `DATABASE_URL` для локальной базы.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python -m src
```

При запуске бот также создаёт отсутствующие таблицы. Сервис миграций в Docker запускается отдельно; Compose ожидает готовности PostgreSQL, но бот не ожидает завершения миграций.

## 🛠 Разработка

Стек: Python, aiogram 3, PostgreSQL, SQLAlchemy, Alembic и dependency-injector. Тексты сообщений находятся в `src/configs/config.yaml`.

```bash
pip install pytest-asyncio ruff
pytest tests -q
ruff check src tests
```

## 📄 Лицензия

[MIT](LICENSE) · [Канал](https://t.me/blazevx_self) · [Автор](https://t.me/blazevx)
