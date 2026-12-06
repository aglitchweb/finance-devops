FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DATABASE_PATH=/data/finance.db
ENV BACKUP_DIR=/backups
ENV LOG_LEVEL=INFO

WORKDIR /app

# Создание непривилегированного пользователя
RUN groupadd --gid 10001 app && \
    useradd --uid 10001 \
    --gid app \
    --no-create-home \
    --shell /usr/sbin/nologin app && \
    mkdir -p /data /backups && \
    chown -R 10001:10001 /app /data /backups

# Установка зависимостей
COPY requirements.txt ./

RUN python -m pip install --no-cache-dir -r requirements.txt

# Копирование исходного кода
COPY --chown=10001:10001 app.py backup.py ./

COPY --chown=10001:10001 templates ./templates

# Использование непривилегированного пользователя
USER 10001:10001

EXPOSE 5000

# Запуск приложения через Gunicorn
CMD ["gunicorn", "--workers", "2", "--bind", "0.0.0.0:5000", "--access-logfile", "-", "--error-logfile", "-", "app:app"]