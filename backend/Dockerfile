FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY adal ./adal
RUN pip install --no-cache-dir --no-deps .

# Данные монтируются в /data (make predict)
VOLUME ["/data"]
ENTRYPOINT ["adal"]
CMD ["--help"]
