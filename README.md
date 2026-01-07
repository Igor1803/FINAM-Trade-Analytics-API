# FINAM Trade Analytics API

Аналитический сервис на FastAPI для работы с FINAM Trade API.

## 🚀 Возможности

- Интеграция с FINAM Trade API с JWT аутентификацией
- Получение данных о сделках, поручениях и транзакциях
- Аналитика торговой активности
- Генерация отчётов в форматах JSON, CSV, Excel, HTML, PDF
- Кэширование и rate limiting
- Автоматическая документация API

## 📋 Требования

- Python 3.11+
- FINAM Trade API доступ (Secret Key и Account ID)

## 🛠 Установка

```bash
# Клонирование репозитория
git clone <repository-url>
cd finam-analytics-api

# Установка зависимостей
pip install -r requirements.txt

# Настройка конфигурации
cp .env.example .env
# Отредактируйте .env файл с вашими FINAM credentials

# Запуск
uvicorn app.main:app --reload
```

## 🐳 Docker

```bash
# Настройте .env файл
cp .env.example .env

# Запуск через Docker Compose
docker-compose up --build
```

## 📚 API

После запуска доступна документация:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Основные эндпоинты:

- `GET /health` - Проверка состояния
- `GET /analytics/trades` - Получение сделок
- `GET /analytics/orders` - Получение поручений
- `GET /analytics/transactions` - Получение транзакций
- `POST /analytics/report` - Генерация отчёта
- `POST /analytics/report/download` - Скачивание отчёта

## ⚙️ Конфигурация

Основные переменные в `.env`:

```env
FINAM_SECRET_KEY=your_secret_key
FINAM_ACCOUNT_ID=your_account_id
FINAM_API_BASE_URL=https://trade-api.finam.ru
```

## 📄 Лицензия

MIT License