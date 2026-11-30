# Synthetic demo data

The demo generator is `ml-service/app/preprocessing/demo.py`. It deterministically generates 12 users × 60 dates × 6 events, using seed 42. Six reference-style session IDs are included. No scores or model performance metrics are assigned by the generator.

When `DEMO_MODE=true`, the ML service writes the generated sessions to its processed-data volume. The Java backend imports them into PostgreSQL and queues real three-model training. Raw CERT CSVs are not bundled. The integration smoke test generates its own separate synthetic CSV fixture at run time.
