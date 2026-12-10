FROM ghcr.io/cirruslabs/flutter:stable AS frontend
WORKDIR /build/frontend
COPY frontend/pubspec.yaml frontend/pubspec.lock ./
RUN flutter pub get
COPY frontend/ ./
RUN flutter build web --release --no-pub --dart-define=API_URL=/api

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FRONTEND_DIR=/app/web \
    DATABASE_PATH=/data/farm.db \
    PORT=8000
WORKDIR /app
COPY backend/pyproject.toml ./
RUN pip install --no-cache-dir .
COPY backend/app ./app
COPY --from=frontend /build/frontend/build/web ./web
RUN mkdir -p /data
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.deployment:app --host 0.0.0.0 --port ${PORT}"]
