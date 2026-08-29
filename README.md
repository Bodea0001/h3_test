## Запуск

Для проекта нужны Python 3.14 и uv

```bash
uv sync
uv run granian --interface asgi --working-dir src/h3_test --log-config src/h3_test/granian_logging.json main:app
```

Запуск занимает примерно 12–15 секунд, т.к. в это время приложение собирает датасет и делает вычисления, чтобы потом эндпоинты отрабатывали быстрее


## Настройка датасета

Исходные параметры можно изменить переменными окружения:

```bash
DATASET_LATITUDE=56
DATASET_LONGITUDE=38
DATASET_RADIUS=7
DATASET_RESOLUTION=12
```

Радиус указывается в километрах.
