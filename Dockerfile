FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    VERBUM_DB_PATH=/data/verbum.db
COPY backend /app/backend
COPY frontend /app/frontend
RUN mkdir -p /data && useradd -r -u 1001 verbum && chown -R verbum:verbum /app /data
USER verbum
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/health', timeout=3)" || exit 1
CMD ["python3", "backend/server.py"]
