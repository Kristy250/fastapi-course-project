# Task Manager API

Учебный сквозной проект по дисциплине «Веб-программирование» на FastAPI.

## Запуск (лабораторная работа №1)

```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate          # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Документация

После запуска доступна по адресу:

```
http://127.0.0.1:8000/docs
```

## API (v1)

| Метод | Маршрут | Назначение |
|---|---|---|
| GET | /api/v1/tasks | список задач |
| GET | /api/v1/tasks/{id} | задача по идентификатору |
| POST | /api/v1/tasks | создание задачи (201) |
| PUT | /api/v1/tasks/{id} | обновление задачи |
| DELETE | /api/v1/tasks/{id} | удаление задачи (204) |

> Данные хранятся в памяти приложения и сбрасываются при перезапуске сервера.
> Подключение базы данных выполняется в лабораторной работе №2.
