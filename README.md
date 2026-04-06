# Контрольная работа №3 - FastAPI (Аутентификация, RBAC, CRUD, Rate Limiting)

Репозиторий содержит решение КР №3 по технологиям разработки серверных приложений.

## 🚀 Установка и запуск

1. **Склонируйте репозиторий:**
   ```bash
   git clone https://github.com/coldw1nd/fastapi_kr3.git
   cd fapi_kr3
   ```
2. **Создайте и активируйте виртуальное окружение:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Для Mac/Linux
   # venv\Scripts\activate   # Для Windows
   ```
3. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Настройте переменные окружения:**
   Скопируйте файл `.env.example` в `.env`:
   ```bash
   cp .env.example .env
   ```
5. **Запустите сервер:**
   ```bash
   uvicorn main:app --reload
   ```

*(База данных `database.db` в формате SQLite и таблицы создадутся автоматически при первом запуске).*

## 🔒 Доступ к документации (Задание 6.3)
В режиме `MODE=DEV` документация защищена Basic Auth:
- **URL**: `http://127.0.0.1:8000/docs`
- **Логин**: `admin`
- **Пароль**: `secret`

При `MODE=PROD` доступ к `/docs`, `/redoc` и `/openapi.json` возвращает `404 Not Found`.

## 🧪 Тестирование эндпоинтов (curl)

**1. Регистрация пользователя:**
```bash
curl -X POST "http://127.0.0.1:8000/register" -H "Content-Type: application/json" -d '{"username": "alice", "password": "qwerty123"}'
```

**2. Авторизация (Получение JWT-токена):**
```bash
curl -X POST "http://127.0.0.1:8000/login" -H "Content-Type: application/json" -d '{"username": "alice", "password": "qwerty123"}'
```
*(Скопируйте `access_token` из ответа для следующих запросов)*

**3. Доступ к защищенному ресурсу (RBAC):**
```bash
curl -X GET "http://127.0.0.1:8000/protected_resource" -H "Authorization: Bearer ВАШ_ТОКЕН_ЗДЕСЬ"
```

**4. Создание Todo (CRUD):**
```bash
curl -X POST "http://127.0.0.1:8000/todos" -H "Content-Type: application/json" -d '{"title": "Buy groceries", "description": "Milk, eggs, bread"}'
```

**5. Получение Todo:**
```bash
curl -X GET "http://127.0.0.1:8000/todos/1"
```