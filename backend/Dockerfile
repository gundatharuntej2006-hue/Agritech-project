# backend/Dockerfile - build context is the repo root (see docker-compose.yml)
FROM python:3.13.2-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY core/ core/
COPY backend/ backend/
ENV ARTIFACT_DIR=/app/artifacts
EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
