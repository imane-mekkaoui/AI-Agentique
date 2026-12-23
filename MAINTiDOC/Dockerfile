FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN uv sync --frozen --no-dev

ENV PYTHONUNBUFFERED=1
EXPOSE 8001

CMD ["uv", "run", "uvicorn", "maintidoc.api.app:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8001"]
