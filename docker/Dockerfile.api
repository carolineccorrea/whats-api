FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml /app/
RUN pip install --no-cache-dir \
    fastapi \
    "uvicorn[standard]" \
    python-dotenv \
    httpx \
    "pydantic[email]" \
    python-multipart \
    websockets \
    "redis>=4.5.0" \
    "motor>=3.0.0" \
    "pymongo>=4.0.0" \
    "bcrypt>=4.0.0" \
    "python-jose[cryptography]>=3.3.0" \
    "passlib[bcrypt]>=1.7.4" \
    "email-validator>=2.0.0"

COPY src/ /app/src/

EXPOSE 8080

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080"]
