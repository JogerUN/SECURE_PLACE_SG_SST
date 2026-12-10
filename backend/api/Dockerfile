FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY tests ./tests
COPY alembic.ini pyproject.toml ./
COPY migrations ./migrations

RUN groupadd -g 10001 secureplace && useradd -u 10001 -g secureplace -m secureplace \
    && install -d -o secureplace -g secureplace -m 0700 /data/uploads
USER 10001:10001
EXPOSE 8000

CMD ["sh", "-c", "umask 077 && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log --no-proxy-headers"]
