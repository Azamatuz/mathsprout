# One image: Vue is built in stage 1, then served by Django (WhiteNoise) +
# gunicorn in stage 2. Used by both the web service and the daily cron job.

# --- stage 1: build the Vue app ------------------------------------------------
FROM node:22-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- stage 2: Django ---------------------------------------------------------------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod \
    FRONTEND_DIST=/app/frontend_dist \
    PORT=8000
WORKDIR /app/backend

COPY backend/requirements.txt backend/requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

COPY backend/ ./
COPY --from=frontend /app/frontend/dist /app/frontend_dist

# Admin CSS/JS into staticfiles/ (fake secrets: nothing is served at build time).
RUN SECRET_KEY=build-only DATABASE_URL=sqlite:////tmp/build.db python manage.py collectstatic --noinput

RUN useradd --create-home app && chown -R app /app
USER app
EXPOSE 8000
CMD ["sh", "./start.sh"]
