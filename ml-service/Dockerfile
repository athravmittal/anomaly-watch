FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.8.0 /uv /usr/local/bin/uv
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/uv UV_HTTP_TIMEOUT=180 uv pip install --system -r requirements.txt
COPY app app
COPY main.py .
RUN groupadd -g 2000 shared && useradd -u 1000 -m -g shared ml && mkdir -p /data /artifacts && chown -R ml:shared /app /data /artifacts
USER ml
ENV DATA_DIR=/data ARTIFACT_DIR=/artifacts PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
