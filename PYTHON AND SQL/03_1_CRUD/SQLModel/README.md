# Jobs API

A small CRUD API for job listings, built with FastAPI, SQLModel and SQLite.

## Setup

Requires Python 3.10 or newer. Run these commands from this folder:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to try the endpoints. If port 8000 is in use, add `--port 8001`.

The SQLite database (`job.db`) is created automatically on first run.

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| POST | `/jobs` | Create a job |
| GET | `/jobs` | List all jobs |
| GET | `/jobs/{id}` | Get one job |
| PATCH | `/jobs/{id}` | Update only the fields you send |
| DELETE | `/jobs/{id}` | Delete a job |

A job has a `title`, a `company` and an optional `location`. Unknown ids return 404.

## Structure

```
app/
├── main.py         creates the app and connects the routers
├── database.py     engine and session
├── models.py       database tables
├── schemas.py      request and response models
└── routers/
    └── jobs.py     /jobs endpoints
```
