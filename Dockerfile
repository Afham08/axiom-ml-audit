FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock LICENSE ./
COPY dataleak ./dataleak
RUN uv sync --locked --no-dev --no-editable
ENV DATALEAK_DB=/history/audits.sqlite
CMD ["/app/.venv/bin/uvicorn","dataleak.api:app","--host","0.0.0.0","--port","8000","--limit-concurrency","16"]

