FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

COPY src ./src


EXPOSE 5537

CMD ["uv", "run", "--frozen", "python", "-m","src.interview_app.interview"]
