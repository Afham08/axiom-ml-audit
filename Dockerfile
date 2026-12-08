FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock LICENSE ./
COPY axiom_ml_audit ./axiom_ml_audit
RUN uv sync --locked --no-dev --no-editable
ENV AXIOM_DB=/history/audits.sqlite
CMD ["/app/.venv/bin/uvicorn","axiom_ml_audit.api:app","--host","0.0.0.0","--port","8000","--limit-concurrency","16"]

