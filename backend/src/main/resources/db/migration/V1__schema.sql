CREATE TABLE users (
 id UUID PRIMARY KEY, username VARCHAR(80) NOT NULL UNIQUE, display_name VARCHAR(120) NOT NULL,
 password_hash VARCHAR(200) NOT NULL, enabled BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE roles (name VARCHAR(30) PRIMARY KEY);
INSERT INTO roles VALUES ('ADMIN'),('ANALYST'),('ML_ENGINEER');
CREATE TABLE user_roles (user_id UUID REFERENCES users(id), role VARCHAR(30) REFERENCES roles(name), PRIMARY KEY(user_id,role));
CREATE TABLE datasets (
 id VARCHAR(80) PRIMARY KEY, name VARCHAR(200) NOT NULL, mode VARCHAR(10) NOT NULL, status VARCHAR(30) NOT NULL,
 files TEXT NOT NULL DEFAULT '[]', report TEXT NOT NULL DEFAULT '{}', created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE behavioural_sessions (
 id VARCHAR(80) PRIMARY KEY, dataset_id VARCHAR(80) NOT NULL REFERENCES datasets(id), user_id VARCHAR(100) NOT NULL,
 department VARCHAR(100) NOT NULL, started_at TIMESTAMPTZ NOT NULL, ended_at TIMESTAMPTZ NOT NULL,
 ground_truth INTEGER CHECK (ground_truth IN (0,1)), status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','CONFIRMED','DISMISSED')),
 revision BIGINT NOT NULL DEFAULT 0
);
CREATE INDEX sessions_dataset_date ON behavioural_sessions(dataset_id,started_at DESC);
CREATE INDEX sessions_user ON behavioural_sessions(user_id);
CREATE TABLE session_events (
 id UUID PRIMARY KEY, session_id VARCHAR(80) REFERENCES behavioural_sessions(id), position INTEGER NOT NULL,
 timestamp TIMESTAMPTZ NOT NULL, type VARCHAR(80) NOT NULL, resource TEXT NOT NULL, description TEXT NOT NULL,
 metadata TEXT NOT NULL DEFAULT '{}', UNIQUE(session_id,position)
);
CREATE TABLE model_versions (
 id UUID PRIMARY KEY, dataset_id VARCHAR(80) REFERENCES datasets(id), architecture VARCHAR(20) NOT NULL,
 name VARCHAR(100) NOT NULL, trained_at TIMESTAMPTZ NOT NULL, mode VARCHAR(10) NOT NULL,
 metadata TEXT NOT NULL, artifact TEXT NOT NULL
);
CREATE TABLE model_evaluations (model_id UUID PRIMARY KEY REFERENCES model_versions(id), metrics TEXT NOT NULL);
CREATE TABLE anomaly_scores (
 session_id VARCHAR(80) REFERENCES behavioural_sessions(id), model_id UUID REFERENCES model_versions(id),
 architecture VARCHAR(20) NOT NULL, score DOUBLE PRECISION NOT NULL CHECK(score>=0 AND score<=1), reconstruction_error DOUBLE PRECISION NOT NULL,
 top_signal TEXT NOT NULL, explanation TEXT NOT NULL, evidence TEXT NOT NULL, scored_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 PRIMARY KEY(session_id,model_id)
);
CREATE INDEX anomaly_rank ON anomaly_scores(architecture,score DESC);
CREATE TABLE analyst_feedback (
 id UUID PRIMARY KEY, session_id VARCHAR(80) REFERENCES behavioural_sessions(id), analyst_id UUID REFERENCES users(id),
 decision VARCHAR(20) NOT NULL CHECK(decision IN ('CONFIRMED','DISMISSED')), score DOUBLE PRECISION NOT NULL,
 model_id UUID REFERENCES model_versions(id), comment VARCHAR(2000) NOT NULL, reconsideration BOOLEAN NOT NULL DEFAULT FALSE,
 reason VARCHAR(2000) NOT NULL DEFAULT '', revision BIGINT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE(session_id,revision)
);
CREATE TABLE audit_logs (
 id UUID PRIMARY KEY, timestamp TIMESTAMPTZ NOT NULL DEFAULT now(), actor VARCHAR(120) NOT NULL, actor_role VARCHAR(100) NOT NULL,
 action VARCHAR(60) NOT NULL, entity VARCHAR(150) NOT NULL, details TEXT NOT NULL
);
CREATE INDEX audit_time ON audit_logs(timestamp DESC);
CREATE TABLE configuration (key VARCHAR(80) PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO configuration VALUES ('active_model','hybrid'),('active_dataset','demo'),('inactivity_minutes','60'),('source_timezone','UTC');
CREATE TABLE jobs (
 id UUID PRIMARY KEY, ml_job_id UUID UNIQUE NOT NULL, kind VARCHAR(30) NOT NULL, dataset_id VARCHAR(80) REFERENCES datasets(id),
 status VARCHAR(20) NOT NULL, progress DOUBLE PRECISION NOT NULL DEFAULT 0, detail TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '{}',
 actor VARCHAR(120) NOT NULL, actor_role VARCHAR(100) NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE raw_log_metadata (
 id UUID PRIMARY KEY, dataset_id VARCHAR(80) REFERENCES datasets(id), filename VARCHAR(200) NOT NULL, storage_path TEXT NOT NULL, bytes BIGINT NOT NULL
);
CREATE TABLE transfer_learning_experiments (id UUID PRIMARY KEY, dataset_id VARCHAR(80) REFERENCES datasets(id), result TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE revoked_tokens (jti VARCHAR(80) PRIMARY KEY, expires_at TIMESTAMPTZ NOT NULL);
-- Application role never mutates history. An accidental UPDATE/DELETE fails at the database boundary.
CREATE FUNCTION immutable_history() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'History is append-only'; END $$;
CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON audit_logs FOR EACH ROW EXECUTE FUNCTION immutable_history();
CREATE TRIGGER feedback_immutable BEFORE UPDATE OR DELETE ON analyst_feedback FOR EACH ROW EXECUTE FUNCTION immutable_history();
