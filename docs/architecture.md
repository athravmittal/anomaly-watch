# Architecture

Anomaly Watch implements the supplied presentation’s pipeline and the five screenshot layouts. The explicit implementation prompt specifies React and supersedes the presentation’s Streamlit reference. No automatic enforcement exists.

```mermaid
flowchart LR
    A[React / Vite / TypeScript] -->|REST + HttpOnly JWT cookie| B[Spring Boot 3 / Java 21]
    B -->|JPA + JDBC / Flyway| C[(PostgreSQL)]
    B -->|REST + service credential| D[FastAPI / PyTorch]
    B --> E[Raw CSV filesystem storage]
    D --> E
    D --> F[Versioned model artifacts + persistent jobs]
```

The browser communicates only with Spring Boot through a same-origin development proxy or Nginx. The ML container and database have no public application routes. PostgreSQL is bound to loopback for local development. Nginx serves the SPA and proxies `/api`, `/v3`, and `/swagger-ui`.

Spring Boot owns authentication, fresh role lookup, session and score storage, analyst transactions, dataset metadata, jobs, and immutable history. JPA models users and locked sessions. JDBC handles bulk imports, versioned scores, aggregation, and append-only records. Flyway owns schema changes; Hibernate validates mapped entities.

FastAPI owns normalization, disk-staged ordering/deduplication, user sessionization, feature engineering, models, training, evaluation, inference, evidence, and transfer experiments. A single-worker executor runs long jobs. Atomic JSON files persist job progress and artifacts. Restarted jobs become FAILED explicitly and can be resubmitted. This development implementation is designed for one ML worker process; distributed queues, multi-instance coordination and automatic resume are future infrastructure work.

The backend polls ML jobs, imports completed results and records an audit event. Training becomes complete in the backend only after metadata and scores have been imported. PostgreSQL scores reference exact immutable model versions. Switching architecture changes subsequent scoring and queries; it does not rewrite old scores or feedback. Selecting a dataset selects its own fitted models. A newly processed dataset is unscored until training completes.

Three named volumes persist PostgreSQL, raw/processed data, and model artifacts across `docker compose down` / `up`. Storage initialization assigns a common group to the backend and ML service. Model binaries stay out of PostgreSQL. No application credentials are included in the deliverable archive.

# Decisions and concurrency

Feedback locks a session row with `PESSIMISTIC_WRITE` and commits its status, version, feedback and audit entry together. The feedback revision is unique per session. Repeated decisions return 409. Explicit reconsideration requires a reason and appends a new record. Historical scores and analyst comments survive later training or user disabling.

PostgreSQL triggers reject UPDATE and DELETE on audit and feedback tables. Ordinary analysts cannot access the audit API. ADMIN controls users and configuration. ML_ENGINEER controls uploads, training, active models and transfer experiments. ADMIN has these capabilities as well. ANALYST and ADMIN may review sessions. No route accepts client-supplied anomaly scores.

# Authentication

BCrypt hashes passwords. HS256 JWTs have issuer validation, one-hour expiry, unique JTI, an HttpOnly SameSite=Strict cookie, and server-side logout revocation. Enabled status and current database roles are checked on every authenticated request. Browser mutation requests must carry `X-Requested-With: AnomalyWatch` and an allowed Origin. CORS allows only `FRONTEND_ORIGIN`. Explicit bearer tokens support CLI tools. The React app stores no tokens in localStorage. Login has a per-process rate limit. Enable HTTPS and `COOKIE_SECURE=true` outside loopback development; use managed identity, distributed rate limits and key rotation for production.

# Reliability boundaries

Model import is idempotent and scores are unique by session/version. A failed ML connection returns 503 at job submission. A running job retains its last durable progress while polling retries. Background job errors are visible to users. Dataset processing validates filesystem paths under the shared raw root. One dataset may contain multiple CSV sources, processed together. For very large releases, normalization is chunked and ordered on disk, but session materialization and training still require memory proportional to the processed dataset. This is a working research application, not a certified enterprise SIEM.

The JWT configuration uses Spring Security’s documented resource-server extension points: [JWT resource-server reference](https://docs.spring.io/spring-security/reference/6.5/servlet/oauth2/resource-server/jwt.html). Transformer decoder masks follow the [PyTorch decoder API](https://docs.pytorch.org/docs/main/generated/torch.nn.TransformerDecoder.html). The application’s own tests and local runtime checks establish the behaviour reported in `verification.md`.
