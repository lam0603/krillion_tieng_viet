FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_DB_PATH=/data/db.sqlite3
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home game && mkdir -p /data && chown game:game /data /app
USER game
RUN DJANGO_DEBUG=0 DJANGO_SECRET_KEY=build-only-secret-key DJANGO_ALLOWED_HOSTS=localhost python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py seed_topics && exec daphne -b 0.0.0.0 -p 8000 config.asgi:application"]
