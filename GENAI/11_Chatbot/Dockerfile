# Backend: FastAPI on port 8000
FROM python:3.13-slim

WORKDIR /app

# Show print() output in `docker compose logs` immediately
ENV PYTHONUNBUFFERED=1
ENV TIKTOKEN_CACHE_DIR=/opt/tiktoken

# Requirements first, so code changes don't reinstall every package
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# tiktoken downloads its encoding on first use. Doing it here means the
# container doesn't have to fetch it on startup.
RUN python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

COPY main.py .
COPY app ./app

# SQLite lives in /data, which docker-compose.yml mounts as a volume
ENV DB_PATH=/data/chatbot.db
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser

EXPOSE 8000

# 0.0.0.0 so the API can be reached from outside the container
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
