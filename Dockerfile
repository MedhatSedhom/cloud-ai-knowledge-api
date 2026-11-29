# --- build stage: install dependencies into a virtualenv ---
FROM python:3.12-slim AS build
WORKDIR /app
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

# --- runtime stage: small image, non-root user ---
FROM python:3.12-slim
ENV PATH="/venv/bin:$PATH" PYTHONUNBUFFERED=1 DB_PATH=/data/knowledge.db
RUN useradd --create-home --uid 10001 appuser && mkdir /data && chown appuser /data
WORKDIR /app
COPY --from=build /venv /venv
COPY app ./app
COPY data ./data
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
