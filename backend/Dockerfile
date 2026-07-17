# OpenMGCS Backend Dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY mgcs_platform/ ./mgcs_platform/
COPY decision_profiles/ ./decision_profiles/
# Environment
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 10001 openmgcs && mkdir -p /app/data && chown -R openmgcs:openmgcs /app
USER openmgcs

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "mgcs_platform.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
