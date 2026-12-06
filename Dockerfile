FROM python:3.15-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# One process with several threads, so a slow request (for example the first
# resize of a thumbnail) doesn't hold up everyone else. Threads rather than
# extra processes because the app uses SQLite and seeds its data on start-up,
# which several processes would each try to do. Override with GUNICORN_THREADS.
ENV GUNICORN_THREADS=4

CMD ["sh", "-c", "flask --app 'app:create_app(False)' db upgrade && exec gunicorn --bind 0.0.0.0:8000 --workers 1 --worker-class gthread --threads \"$GUNICORN_THREADS\" run:app"]