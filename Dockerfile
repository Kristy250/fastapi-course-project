# Официальный образ Python: внутри уже есть интерпретатор и pip
FROM python:3.12-slim

WORKDIR /app

# Зависимости копируем первыми: этот слой кешируется, и при правках
# кода пакеты не устанавливаются заново
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Исходный код; мусор (venv, __pycache__, базы данных, .env) отсекает .dockerignore
COPY . .

EXPOSE 8000

# При старте контейнера: применить миграции к базе, затем поднять сервер.
# alembic берёт DATABASE_URL из переменных окружения (их задаёт docker-compose)
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
