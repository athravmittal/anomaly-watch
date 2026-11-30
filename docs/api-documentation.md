# API contracts

The authored **backend.openapi.json** is the design contract. The generated **Anomaly Watch Contract** collection derives from it. The separate **Anomaly Watch Smoke** collection adds executable workflow assertions, without destructive generated CRUD requests. Runtime Springdoc provides Swagger UI; FastAPI’s schema is exported to **ml.openapi.json**. Refresh the exported ML schema after changing Pydantic models/routes.

## Conventions

Backend root: `http://localhost:8080/api/v1`. Protected requests need a bearer JWT or the application’s HttpOnly cookie. Browser writes also need `X-Requested-With: AnomalyWatch` and the configured Origin. Login returns `{token, expiresIn, user}` and sets the cookie. Logout revokes the JTI. Never log tokens or commit passwords.

Validation errors use HTTP 400; unknown entities 404; insufficient permissions 403; duplicate/conflicting feedback or dataset states 409; ML validation rejection 422; unavailable/failing ML dependency 503. The JSON error body contains `message` and `timestamp` for application/controller errors. Spring Security may produce an empty 401 body for unauthenticated requests; clients must use the status code. Upload size violations use 413.

Lists use `{items, total, page?, size?}`. Models use `{models}` and experiments use `{experiments}`. Most timestamps are ISO UTC instants. Display times in the dashboard explicitly use UTC to align with the normalized event timeline.

## Endpoints

| Resource | Operations and permissions |
| --- | --- |
| Auth | POST `/auth/login`, POST `/auth/logout`, GET `/auth/me` |
| Users | GET/POST `/users`, GET/PUT/DELETE `/users/{id}` — ADMIN; DELETE disables the user and preserves historical references |
| Datasets | GET `/datasets`, GET `/datasets/{id}`, POST `/datasets/upload`, POST `/datasets/{id}/process`, GET `/datasets/{id}/processing-status`, PUT `/datasets/active`; mutations require ADMIN or ML_ENGINEER |
| Sessions | GET `/sessions`, `/sessions/ranked`, `/sessions/statistics`, `/sessions/{id}` |
| Detection | POST `/detection/score` — ADMIN/ML_ENGINEER; GET `/detection/status` |
| Feedback | POST `/feedback` — ADMIN/ANALYST; GET `/feedback`, `/feedback/{id}` |
| Models | GET `/models`, `/models/comparison`, `/models/active`, `/models/{id}/metrics`; PUT `/models/active`, POST `/models/train` — ADMIN/ML_ENGINEER; GET `/models/train/{jobId}` |
| Experiments | POST `/experiments` — ADMIN/ML_ENGINEER; GET `/experiments` |
| Audit | GET `/audit`, `/audit/{id}` — ADMIN |
| Dashboard | GET `/dashboard/overview` |
| Configuration | GET/PUT `/configuration` — ADMIN |

`/sessions/ranked` always sorts descending by default, with a selectable sort query shared with the sessions endpoint. Use `threshold=0.6` explicitly to restrict the ranked list. The dashboard always supplies it. Supported queries: `model=lstm|transformer|hybrid`, `status=PENDING|CONFIRMED|DISMISSED`, `threshold` in [0,1], `search` for ID/user substring, `user` for exact user ID, `from` and `to` ISO dates, zero-based `page`, `size` 1..100, `sort=score|date|id`, and `direction=asc|desc`.

Feedback list queries: `decision`, `direction`, `page`, `size`. Audit list queries: `actor`, `action`, `from`, `to`, `direction`, `page`, `size`. Feedback and audit are newest-first unless requested otherwise.

## Request examples

Record an analyst decision:

```json
{
  "sessionId": "S-20417",
  "decision": "CONFIRMED",
  "model": "hybrid",
  "comment": "Reviewed with resource owner"
}
```

A second ordinary decision returns 409. Explicit reconsideration includes `"reconsider": true` and a nonempty `"reason"`; it appends a new decision instead of overwriting the first.

Select a model with `PUT /models/active`:

```json
{"model":"hybrid"}
```

Submit training with `POST /models/train` (202), then poll `/models/train/{id}`. Training parameters are validated by the shared ML request schema:

```json
{
  "epochs":8,
  "hidden":24,
  "layers":1,
  "dropout":0.1,
  "batchSize":32,
  "learningRate":0.003,
  "optimizer":"adam",
  "sequenceLength":24,
  "seed":42
}
```

The backend supplies the active dataset ID. The default trains all three architectures. The job response contains `id`, `kind`, `status`, `progress`, `detail`, `createdAt`, and completed `result`. Status is QUEUED, RUNNING, COMPLETED or FAILED. Progress reaches backend COMPLETED only after score import. `/models/train/{id}` retrieves any ML job type, including experiments; dataset processing also has its own status endpoint.

Upload CSV files as multipart field `files` (repeat once per file), with optional `name`. To adapt a release, call `POST /datasets/{id}/process` with:

```json
{"fieldMap":{"timestamp":"event_time","userId":"employee_id","resource":"target_path"}}
```

Only normalized field keys documented in `app/preprocessing/pipeline.py` are mapped. Configure the source timezone/inactivity through Administration or `/configuration`. A successful process selects the uploaded dataset. `PUT /datasets/active` with `{"datasetId":"demo"}` returns to the processed synthetic demo without deleting other datasets.

## ML service

ML is internal to Compose. All `/ml` routes require `X-Service-Key`. `/health` is public. Requests and generated documentation expose this as an API-key security scheme.

| Route | Behaviour |
| --- | --- |
| POST `/ml/preprocess`, `/ml/sessionize` | Queue the same validated CSV normalization/sessionization pipeline |
| GET `/ml/datasets/{dataset_id}` | Processed sessions and report for backend import |
| POST `/ml/train` | Queue real training; GET `/ml/train/{job_id}` / `/ml/jobs/{job_id}` returns progress |
| POST `/ml/score` | Direct inference; POST `/ml/score-job` queues inference |
| POST `/ml/explain` | Generate evidence for a selected session from actual inference |
| GET `/ml/models`, `/ml/models/compare` | Immutable model metadata, optionally filtered by `datasetId` |
| POST `/ml/transfer-learning/experiment` | Queue the source/target day 5/10/20 study |
| GET `/ml/transfer-learning/results` | Stored experiment results |

Filesystem paths accepted by preprocessing must resolve inside the configured raw-data root. Training cannot accept arbitrary artifact paths. Models are selected by stored IDs and loaded using `weights_only=True`.

## Reusable checks

`python3 scripts/run-postman.py` obtains short-lived local JWTs, supplies them as iteration data through stdin, runs the checked-in collection, and revokes the analyst token at the end. No credential argument, environment file or report file is written by this runner. A pending scored session is required because the suite records a labelled synthetic review. A signed-in Postman workspace is unnecessary for local execution; nothing is published.

`postman/simulations/ml-failure` serves only the ML training-submission HTTP 500 boundary. Configure a separate real backend with `ML_URL=http://host.docker.internal:4010/ml` when testing from Docker Desktop; the route key is the first `ml` segment. The backend remains real and uses PostgreSQL. This fixture establishes the observed 500-to-503 submission behaviour, not all network/partial-write failure cases.
