# Delivery verification — 3 November 2026

The application was built and run locally on Apple Silicon using Docker Desktop. Java runtime was 21, Python was 3.12, PostgreSQL was 17, and PyTorch was 2.7.1. No actual CERT dataset was supplied or used.

| Check | Result | What it establishes |
| --- | --- | --- |
| Frontend production build | PASS | TypeScript compilation and Vite asset generation |
| React workflow tests | 6 passed | Navigation destinations, backend filter/search queries, session selection, decision submission, empty history and role-aware audit rendering |
| Spring Boot integration tests | 8 passed | Real isolated PostgreSQL, JWT/RBAC, repository access, persistent decisions/audits, concurrency conflicts, explicit reconsideration, immutable history, active model selection and token revocation |
| ML tests | 13 passed | CSV aliases/validation, duplicates, user isolation, labels excluded from features, chronological date groups, split boundary exclusion, model shapes/gradients/padding masks, score monotonicity, FPR, calendar-causal transfer, ML authentication and response-contract null handling |
| Full-stack smoke | 22 checks passed | Authentication → evidence → feedback/audit, multipart upload, background preprocessing, three-model optimization, Java-to-Python inference persisted in PostgreSQL and six day 5/10/20 transfer conditions |
| Postman smoke | 14 requests, 22 assertions, 0 failed | Executable local API contract and permission/decision/regression checks; see verbatim `postman-results.txt` |
| ML failure simulation | PASS | Real Java backend + real PostgreSQL + Postman ML HTTP 500 stand-in returned 503, with job count unchanged |
| OpenAPI syntax / collection lint | PASS | Backend OpenAPI 3.0, ML OpenAPI 3.1 and checked-in request artifacts parse without syntax errors |
| Docker Compose | PASS | All four application services start; PostgreSQL, ML and backend report healthy; storage initialization exits successfully |
| Persistence across container replacement | PASS | Sessions, exact model versions, feedback, audit and experiment records survived service recreation using named volumes |
| Browser QA | PASS | Actual cookie sign-in, session selection, synthetic dismissal, feedback and audit propagation, five main views and responsive layouts |
| npm audit | 0 vulnerabilities | Frontend dependency audit at delivery time |

Demo model results are measured on held-out synthetic sessions. See `measured-demo-results.json` for the exact trained version configuration, metrics, split metadata and the completed calendar-causal transfer study. Training duration and latency are machine-specific measurements. No performance advantage for any architecture or transfer condition is assumed.

The CSV smoke fixture is synthetic and labelled as such. It exercises CERT-style ingestion interfaces, not the actual release-specific CERT data or answer files. The system deliberately shows unavailable metrics if labels are missing.

Browser screenshots in `docs/screenshots/` show the running application. Review comments written during testing explicitly identify themselves as synthetic QA. The temporary browser-testing account is disabled after QA; use the configured development accounts.

One harmless upstream Starlette/AnyIO deprecation warning remains in the ML test output. It does not affect passing assertions. Postman CLI 1.76.0 lacks the `postman status` command referenced by the installed skill; local setup was instead verified with `postman init --json --spec ...`, explicit syntax lint, collection lint and an actual collection run. Postman’s optional cloud-account notice did not prevent local execution. No cloud workspace or artifacts were published.
