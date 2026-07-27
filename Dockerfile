FROM python:3.13-slim

WORKDIR /app

# Dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY run.py .
COPY app ./app

# The server binds to SERVER_HOST:SERVER_PORT (defaults 0.0.0.0:8000);
# SERVER_PORT is taken from the .env at runtime.
ENV SERVER_HOST=0.0.0.0 \
    SERVER_PORT=8000
EXPOSE 8000

CMD ["python", "run.py"]
