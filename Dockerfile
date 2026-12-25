FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

RUN addgroup --system nexora && adduser --system --ingroup nexora nexora
COPY pyproject.toml README.md ./
COPY apps ./apps
RUN python -m pip install --no-cache-dir .

USER nexora
EXPOSE 8000
CMD ["uvicorn", "apps.backend.nexora.api:app", "--host", "0.0.0.0", "--port", "8000"]
