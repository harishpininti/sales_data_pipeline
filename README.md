
Sales Data Pipeline - Full-stack example
=======================================

This repository contains a runnable example that demonstrates:
- A Python data pipeline (pandas) to ingest sample inputs, clean, aggregate, and write CSV reports and upsert PostgreSQL.
- SQL schema + seed for PostgreSQL reporting tables.
- A minimal NestJS backend scaffold exposing endpoints to fetch daily aggregates and top products.
- A minimal React frontend scaffold (Create React App style) using Tailwind-ready classes and Redux Toolkit placeholders.
- Docker Compose example to run Postgres + backend + frontend (optional).

How to use (quick):
1. Python pipeline:
   - Create a virtualenv and install requirements.txt
   - Ensure PostgreSQL is running and run src/db/schema.sql and src/db/seed.sql
   - Run: python src/pipeline/run_pipeline_to_db.py --input sample_inputs --db-url postgresql://user:pass@localhost:5432/salesdb

2. Backend:
   - cd src/backend
   - npm install
   - configure .env with DATABASE_URL
   - npm run start:dev

3. Frontend:
   - cd src/frontend
   - npm install
   - npm start

Files included:
- sample_inputs/ (example CSVs)
- src/pipeline/run_pipeline_to_db.py (core pipeline)
- src/db/schema.sql + seed.sql
- src/backend (minimal NestJS scaffold)
- src/frontend (minimal React scaffold)
- docker-compose.yml (example)
