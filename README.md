# Планировщик задач

Итоговый проект по дисциплине «Язык Python для разработчиков». Цель — создать API для управления личными задачами и прогноза их длительности по истории пользователя.

## Локальный запуск

Из корня репозитория выполните команды

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Откройте http://127.0.0.1:8000/docs для просмотра документации API.
