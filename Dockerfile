# syntax=docker/dockerfile:1
# Build (from this directory):
#   docker build -t interview-mcp .
#
# Stdio (default): Cursor / local MCP
#   docker run --rm -i interview-mcp
#
# HTTP — streamable HTTP (MCP path default /mcp, see FASTMCP_STREAMABLE_HTTP_PATH):
#   docker run --rm -p 8000:8000 \
#     -e FASTMCP_TRANSPORT=streamable-http \
#     -e FASTMCP_HOST=0.0.0.0 \
#     -e FASTMCP_PORT=8000 \
#     interview-mcp
#
# HTTP — classic SSE (endpoints /sse + message_path):
#   docker run --rm -p 8000:8000 \
#     -e FASTMCP_TRANSPORT=sse \
#     -e FASTMCP_HOST=0.0.0.0 \
#     interview-mcp
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY src ./src

RUN uv sync --frozen

VOLUME src/interview.db
EXPOSE 5537

CMD ["uv", "run", "--frozen", "python", "src/interview.py"]
