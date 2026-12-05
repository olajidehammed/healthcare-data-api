# Healthcare Data API

A local, educational FastAPI REST backend for fictional outpatient encounters. Demonstrates typed request and response models, CRUD, SQLite persistence, filtering, pagination, reproducible seeding, endpoint tests and container configuration. **Synthetic data only. No real patient records.**

## Run locally

Python 3.11–3.13. From the repository root:

```sh
python -m venv .venv
# Activate the environment for your operating system.
python -m pip install -r requirements-dev.txt
python seed.py
uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for interactive Swagger UI, http://127.0.0.1:8000/redoc for ReDoc, or http://127.0.0.1:8000/openapi.json for the API contract. Seed inserts 120 fictional visits in an empty DB; it refuses to seed a nonempty database. Use `API_DB` to choose another database and `python seed.py --db PATH` for the matching seed. The default is `data/visits.sqlite`; no database is committed.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Database connectivity |
| GET | /visits | Filtered, paginated list |
| POST | /visits | Create (201 with Location header) |
| GET | /visits/{visit_id} | Retrieve |
| PATCH | /visits/{visit_id} | Update selected fields |
| DELETE | /visits/{visit_id} | Delete (204) |
| GET | /summary | Counts and no-show rate |

Example creation:

```sh
curl -X POST http://127.0.0.1:8000/visits -H 'Content-Type: application/json' -d '{"patient_code":"SYN-0001","facility":"Clinic A","service":"Nutrition","visit_date":"2025-01-02","status":"Scheduled"}'
curl 'http://127.0.0.1:8000/visits?status=Scheduled&limit=5&offset=0'
```

Patient codes follow SYN-####; no names, contact details, medical notes or other free-text fields. Multiple visits can share a code. This convention does not prove data are fictional. Statuses and facility/service labels are enums. Invalid inputs yield 422; missing resources return 404. PATCH cannot change patient code and rejects null or empty changes. Date filters are inclusive. Pagination orders by ID and the count and page share a read snapshot; concurrent changes can still shift offset-based pages between requests. No-show rate is no-shows divided by completed plus no-shows (null if zero denominator). No clinical measures or diagnoses are computed.

## Testing

```sh
python -m unittest discover -s tests -v
python build_demo.py
```

18 local integration/unit tests exercise the actual ASGI application with temporary SQLite databases, including CRUD, validation, summary denominators, pagination, persistence and seeding. The static `docs/index.html` is generated from actual local API responses with synthetic data. Enable GitHub Pages from `main` / `docs` for **static documentation only**. Pages cannot execute FastAPI. CI is configured for Python 3.11–3.13 and a Docker smoke test; remote outcomes must be verified after upload.

## Docker (optional)

```sh
docker build -t healthcare-demo .
docker run --rm -p 127.0.0.1:8000:8000 healthcare-demo
```

The container starts with an empty database. Writes are ephemeral without a mounted volume; a persistent mount must permit UID 10001 to write. The image uses a non-root user. Docker build/runtime were not tested locally; CI includes a smoke test. No external backend hosting is included.

## Limitations

This is not an EHR, clinical product or production service. No authentication, authorization, TLS, rate limiting, audit trail, migrations, backup, privacy compliance or production observability. Do not expose the writable API to the public internet or use real data. SQLite is suitable for this limited local demo; concurrency and load testing are not implemented. Direct dependencies are pinned to versions tested locally; transitive dependencies are not locked. AI coding assistance was used; review and understand the implementation before extending it.
