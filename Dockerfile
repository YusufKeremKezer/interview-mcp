FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY src ./src

RUN uv sync --frozen

EXPOSE 5537

CMD ["uv", "run", "--frozen", "python", "src/interview.py"]
