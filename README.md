# Двухсервисная система LLM-консультаций

Проект реализует архитектуру из двух независимых сервисов:

- `auth_service`: регистрация, логин, выпуск JWT, `GET /auth/me`.
- `bot_service`: Telegram-бот на aiogram, проверка JWT, асинхронные LLM-запросы через Celery + RabbitMQ + Redis.

## 1) Архитектура

### Auth Service

- Отвечает только за пользователей и токены.
- Пароли хранятся только в виде bcrypt-хеша.
- JWT содержит `sub`, `role`, `iat`, `exp`.
- Endpoint-ы:
  - `POST /auth/register`
  - `POST /auth/login`
  - `GET /auth/me`

### Bot Service

- Не хранит пользователей и не имеет логики регистрации/логина.
- Принимает JWT через `/token <jwt>` и хранит его в Redis под ключом `token:<tg_user_id>`.
- Проверяет токен локально по `JWT_SECRET` и `JWT_ALG`.
- На обычное сообщение публикует задачу `llm_request` в Celery (RabbitMQ broker).
- Celery worker вызывает OpenRouter и отправляет ответ пользователю.

## 2) Структура

- `auth_service/app/core` — config, security, exceptions
- `auth_service/app/db` — Base, session, models
- `auth_service/app/repositories` — DB-only операции
- `auth_service/app/usecases` — бизнес-логика
- `auth_service/app/api` — deps + routes
- `bot_service/app/core` — config, JWT validate
- `bot_service/app/infra` — Redis, Celery app
- `bot_service/app/services` — OpenRouter client
- `bot_service/app/tasks` — Celery tasks
- `bot_service/app/bot` — dispatcher + handlers + runner

## 3) Локальный запуск (Docker)

1. Заполните секреты:
   - `auth_service/.env` (`JWT_SECRET`)
   - `bot_service/.env` (`TELEGRAM_BOT_TOKEN`, `OPENROUTER_API_KEY`, такой же `JWT_SECRET`)
2. Запустите:
   - `docker compose up -d --build`
3. Проверьте:
   - Auth Swagger: [http://localhost:8000/docs](http://localhost:8000/docs)
   - RabbitMQ UI: [http://localhost:15672](http://localhost:15672) (`guest/guest`)
   - Bot health: [http://localhost:8001/health](http://localhost:8001/health)

## 4) Сценарий демонстрации

1. В Swagger `POST /auth/register` — email в формате `surname@email.com`.
2. `POST /auth/login` — получите `access_token`.
3. `GET /auth/me` с `Authorization: Bearer <token>`.
4. В Telegram боту: `/token <token>`.
5. Отправьте обычный текст.
6. В RabbitMQ UI убедитесь, что очередь получает/обрабатывает сообщения.

## 5) Тесты

### Auth Service

- Unit:
  - bcrypt hash/verify
  - create/decode JWT claims
- Integration:
  - register -> login -> /auth/me
  - duplicate register (409)
  - wrong password (401)
  - no/invalid token for `/auth/me` (401)

### Bot Service

- Unit:
  - JWT decode success/fail
- Mock:
  - `/token` сохраняет токен в Redis (fakeredis)
  - текст без токена не вызывает Celery
  - текст с валидным токеном вызывает `llm_request.delay(...)`
- Integration:
  - OpenRouter client через `respx` без внешнего интернета

Запуск тестов:

- `pytest -q auth_service`
- `pytest -q bot_service`

## Auth Service

### Registration
![Register](docs/screenshots/register.jpg)

### Login
![Login](docs/screenshots/login.png)

### Current user
![Me](docs/screenshots/getme.png)

## Telegram Bot

### Token saved
![Telegram](docs/screenshots/telegram.png)

## RabbitMQ

![RabbitMQ overview](docs/screenshots/rabbitMqoverview.png)

## Tests

![Tests](docs/screenshots/tests.png)
