# Anomaly Watch

**Spotting unusual user behaviour in security logs**  
UCS503 · Software Engineering Lab · Batch 3C43

A working full-stack research application for behavioural anomaly detection. It normalizes logs, builds user sessions, trains three PyTorch autoencoders, ranks reconstruction-based anomaly scores, explains contributing events, and records human analyst decisions. It never blocks users or executes security enforcement.

The five main React dashboard pages follow the supplied screenshots: Triage Queue, All Sessions, Model Comparison, Feedback Log, and Audit Trail. Data & experiments and Administration provide the additional operational workflows.

## Start with Docker

Requirements: Docker Desktop or Docker Engine with Compose, Python 3 for the configuration helper, internet access for the initial image/dependency download, and free loopback ports 5173, 8080, and 5433. Allow several minutes for the first build, especially PyTorch downloads.

```bash
python3 scripts/configure.py
docker compose up --build -d
```

Open **http://localhost:5173**. Use `localhost`, matching `FRONTEND_ORIGIN` in `.env`. The configure script creates unique development secrets and never overwrites an existing `.env`.

| Account | Role | Password |
| --- | --- | --- |
| `analyst` | ANALYST | `DEV_SEED_PASSWORD` from your local `.env` |
| `engineer` | ML_ENGINEER | `DEV_SEED_PASSWORD` from your local `.env` |
| `admin` | ADMIN, ANALYST, ML_ENGINEER | `DEV_SEED_PASSWORD` from your local `.env` |

These accounts are created only when `DEV_SEED_PASSWORD` is set. Change their passwords through Administration after setup. Disable development seeding and demo mode for other deployments. The archive contains no working credentials.

The first demo launch imports **720 deterministic synthetic sessions**, runs real eight-epoch training for all three architectures, and persists the resulting scores. Allow a short time for the queue to populate. Two clearly labelled illustrative feedback records populate the feedback page after scoring. Counts and scores are calculated from the running backend; screenshot numbers are not copied into statistics.

```bash
docker compose ps
docker compose logs --tail=50 backend ml
docker compose down
```

Named volumes retain PostgreSQL data, uploaded files, model versions, and job state across ordinary stop/start cycles. `docker compose down` preserves them.

## Stack and structure

| Layer | Technology |
| --- | --- |
| Frontend | TypeScript, React, Vite, Tailwind CSS, Recharts, Lucide, React Router |
| Backend | Java 21, Spring Boot 3, Spring Security, JWT, Spring Data JPA, Hibernate, Bean Validation, Maven |
| ML | Python 3.12, FastAPI, PyTorch, NumPy, Pandas, scikit-learn, Pydantic, Uvicorn |
| Persistence | PostgreSQL 17, Flyway migrations, versioned filesystem model artifacts |
| Infrastructure | Docker Compose, Nginx, environment configuration |

```text
frontend/src/       Reusable components, pages, context, hooks, API client, types
backend/src/        REST controllers, security, services, entities, repositories, Flyway
ml-service/app/     Adapters, sessionization, features, autoencoders, training, transfer
ml-service/tests/   ML correctness and API validation tests
postman/           OpenAPI contracts, generated collection, smoke suite, failure simulation
scripts/           Configuration and integration-test helpers
data/              Demo examples and local raw/processed storage roots
docs/              Architecture, schema, API, ML methodology, setup, verification
```

React communicates only with Spring Boot. Spring Boot communicates with PostgreSQL and the private FastAPI service. [Architecture and security](docs/architecture.md) describe the boundaries and transaction model.

## Analyst workflow

1. Sign in as `analyst` and open Triage Queue.
2. Adjust the score threshold. The backend recalculates flagged counts, pending reviews, confirmations, and labelled false-positive rate.
3. Select a ranked session to inspect its chronological events, importance indicators, and generated evidence.
4. Add an optional comment and confirm or dismiss. Feedback is saved with analyst identity, timestamp, score and exact model version.
5. Reconsidering a reviewed session requires an explicit reason and appends a new historical decision.
6. Review Feedback Log. Administrators may also view and filter Audit Trail.

Anomaly scores and attention highlights support investigation. They are never proof of malicious intent. Analyst dismissals are separate from ground-truth false positives.

## Upload and train on your data

No CERT CSV dataset was supplied with the references. The included data is synthetic. Obtain the CERT release through its authorized distribution process, then sign in as `engineer` or `admin`.

1. Open **Data & experiments** and upload related CSVs together (`logon.csv`, `device.csv`, `file.csv`, `http.csv`, `email.csv`, and optional LDAP).
2. Select **Process**. The background job validates, normalizes, deduplicates, orders and sessionizes records. View the report for rejected rows and missing columns.
3. The processed dataset becomes active. Its sessions remain **unscored** until training succeeds.
4. Open **Model Compare**, choose epochs/hidden dimensions and select **Start training**. Progress reflects actual optimization, followed by inference and persistent score import.
5. Use the sidebar to choose the active architecture. Older model versions and evaluation details remain available in the version selector.
6. Run **Score sessions** for subsequent inference or **Run transfer experiment** for day 5/10/20 comparisons.

Use Administration to configure inactivity windows and the source timezone. Alternate column names are supported by the `fieldMap` option on the processing API. See [API documentation](docs/api-documentation.md) and [ML methodology](docs/ml-pipeline.md).

## Configuration

`.env.example` lists all variables. `scripts/configure.py` creates `.env` with filesystem mode 0600. Never commit that file.

| Variable | Purpose |
| --- | --- |
| `DB_USER`, `DB_PASSWORD` | Local PostgreSQL credentials |
| `JWT_SECRET` | At least 32 random characters for HS256 signing |
| `ML_SERVICE_KEY` | Backend-to-ML authentication |
| `DEV_SEED_PASSWORD` | Optional development account seeding, at least 12 characters |
| `DEMO_MODE` | Generate synthetic demo data and bootstrap actual training |
| `FRONTEND_ORIGIN` | Exact allowed browser origin, default `http://localhost:5173` |
| `COOKIE_SECURE` | Enable for HTTPS deployments |

For individual service execution, also configure `DATABASE_URL`, `ML_URL`, `DATA_DIR`, and `ARTIFACT_DIR`. See [setup guide](docs/setup-guide.md).

## API documentation

- Backend Swagger UI: http://localhost:8080/swagger-ui/index.html
- Backend runtime schema: http://localhost:8080/v3/api-docs
- Canonical backend contract: [backend.openapi.json](postman/specs/backend.openapi.json)
- FastAPI contract: [ml.openapi.json](postman/specs/ml.openapi.json)
- FastAPI `/docs` is available inside the Compose network at `ml:8000/docs`, or at `localhost:8000/docs` when running ML individually.

The backend prefix is `/api/v1`. Browser authentication uses an HttpOnly cookie; CLI clients use the returned bearer token. ML routes require `X-Service-Key` and are not called by the browser.

## Tests

```bash
cd frontend
npm ci
npm test
npm run build
cd ..

cd ml-service
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
DATA_DIR=../data ARTIFACT_DIR=artifacts PYTHONPATH=. .venv/bin/python -m pytest tests -q
cd ..

cd backend
mvn test
cd ..

# Running Docker stack required. Appends clearly labelled synthetic reviews.
python3 scripts/smoke.py --full

# Optional Postman CLI; short-lived tokens are piped through stdin.
python3 scripts/run-postman.py
```

Backend tests use an isolated real PostgreSQL Testcontainer and require a working Docker daemon. The full smoke test uploads its own synthetic CERT-shaped CSV fixture, processes it, trains all models, verifies persisted inference and runs all transfer conditions. No real CERT performance is claimed. [Verification report](docs/verification.md) records the checks performed during delivery.

## Known limits

- Actual CERT files and release-specific ground-truth answers were not provided. The adapters and processing flow were exercised with synthetic CSV fixtures. Supply and validate your release before claiming CERT results.
- Demo evaluations are genuine calculations on synthetic data, suitable for demonstrating the software. They do not establish real-world detection quality or transfer-learning benefits.
- Chunked ingestion uses SQLite staging on disk, but finalized sessions, feature arrays and inference responses are materialized in memory. Very large releases need partitioned training/inference and paged result transport.
- ML jobs use one durable-file-backed worker per service. Interrupted jobs fail explicitly and require resubmission. Multi-worker/distributed scheduling and automatic resume are not implemented.
- Active dataset and architecture are shared application settings. Raw event content and identifiers require an appropriate organizational retention policy in any real deployment.
- This is a tested local research application. Production operation additionally needs managed secrets, TLS, key rotation, backups, distributed throttling, hardened database ownership, and deployment-specific load/security validation.
