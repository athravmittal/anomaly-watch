# PostgreSQL schema

Flyway migration `V1__schema.sql` owns the schema. Times use `TIMESTAMPTZ` and are normalized to UTC. Identifiers, foreign keys, uniqueness and check constraints protect cross-service imports.

| Table | Responsibility / relationship |
| --- | --- |
| users | Unique username, BCrypt hash, display name and enabled state |
| roles / user_roles | Normalized ADMIN, ANALYST and ML_ENGINEER assignments |
| datasets | Source mode, processing state, file references and validation report |
| raw_log_metadata | Dataset-owned filenames, byte counts and storage paths |
| behavioural_sessions | Dataset, user, department, bounds, optional ground truth, status and revision |
| session_events | Ordered, deduplicated events within a session |
| model_versions | Immutable version metadata, configuration and filesystem artifact reference |
| model_evaluations | Evaluation JSON for the exact version |
| anomaly_scores | Unique session/version reconstruction score, architecture and evidence |
| analyst_feedback | Append-only decision snapshots, analyst, score, exact model, comments and revision |
| audit_logs | Append-only actor, role, action, entity, details and time |
| jobs | Dataset processing, training, scoring and transfer job state / ML job reference |
| transfer_learning_experiments | Persistent experiment results and protocol metadata |
| configuration | Active dataset/model, inactivity window and source timezone |
| revoked_tokens | Revoked JWT JTI and expiry |

`jobs.kind=PREPROCESS` represents dataset processing jobs; `jobs.kind=TRAIN` represents training jobs. Separate tables with identical structures are unnecessary. The JSON fields contain bounded metadata or experiment results, not model binaries or raw CSV datasets. Scores preserve exact model relationships and feedback captures the score used for the decision. Audit and feedback triggers reject mutation.

Session listing uses dataset/date and user indexes. Architecture/score indexing supports ranking. Pagination limits responses to at most 100 records. Audit timestamps have a descending index.
