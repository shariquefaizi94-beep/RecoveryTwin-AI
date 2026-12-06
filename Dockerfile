FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY recoverytwin ./recoverytwin
RUN pip install --no-cache-dir .
RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8080
# Host mapping should be loopback-only: -p 127.0.0.1:8080:8080
CMD ["uvicorn", "recoverytwin.api:app", "--host", "0.0.0.0", "--port", "8080"]
