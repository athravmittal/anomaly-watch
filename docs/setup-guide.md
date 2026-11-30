# Running services individually

Use Java 21, Maven 3.9+, Python 3.12, Node 22+ and PostgreSQL 17. Docker is required for the backend integration tests even when the backend runs locally.

Run `python3 scripts/configure.py` at the project root. Load its variables into your shell without printing them:

```bash
set -a
. ./.env
set +a
```

Start the database:

```bash
docker compose up -d database
```

In the ML terminal, with the same environment loaded:

```bash
cd ml-service
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
export DATA_DIR="$(pwd)/../data"
export ARTIFACT_DIR="$(pwd)/artifacts"
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

In the backend terminal:

```bash
export DATABASE_URL=jdbc:postgresql://localhost:5433/anomalywatch
export ML_URL=http://localhost:8000
export DATA_DIR="$(pwd)/data"
cd backend
mvn spring-boot:run
```

The Java backend and ML process must point to the same raw-data directory. With Docker, Compose mounts the same data volume into both containers. Flyway migrates PostgreSQL automatically. Demo data imports and training begin after ML becomes healthy.

In the frontend terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173` to match the configured allowed origin. Vite proxies `/api` to the Java backend. Use another browser origin only after updating `FRONTEND_ORIGIN` and restarting the backend.

# Docker troubleshooting

First verify `docker info` and `docker compose version`. Start Docker Desktop if the daemon is unavailable. Image/dependency downloads may take several minutes on the first run. Builds use persistent Maven and uv caches so interrupted downloads do not require a full rebuild. Retry a failed network download with `docker compose build`, then `docker compose up -d`.

If a port is busy, choose a new loopback host port in Compose and update `FRONTEND_ORIGIN` if the frontend port changes. ML has no host port in the default Compose configuration.

`docker compose logs --tail=100 backend ml` shows startup and job errors. A processed dataset without model versions deliberately displays Unscored / NOT TRAINED. A failed processing job leaves the dataset eligible for another processing attempt.

Testcontainers is pinned to a release compatible with Docker 29’s API boundary. If running Maven inside a container on Docker Desktop, mount `/var/run/docker.sock` and set `TESTCONTAINERS_HOST_OVERRIDE=host.docker.internal`. Ordinary host execution of `mvn test` does not need that override.
