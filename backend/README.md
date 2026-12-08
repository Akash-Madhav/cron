# Backend Health Service

Production-ready FastAPI backend exposing a `/health` endpoint for external cron tools, uptime monitors, and keep-alive schedulers—with dedicated requirements, live console notifications, and zero Docker dependency.

## Project Structure

```text
backend/
├── app/
│   ├── api/routes/health.py   # GET / HEAD / POST /health endpoint + live console display
│   ├── core/config.py         # Environment & .env settings loader
│   ├── core/logging.py        # Immediate-flush console & JSON log formatters
│   ├── models/schemas.py      # Pydantic v2 response models
│   └── main.py                # FastAPI app factory, security headers, CORS, error handler
├── scripts/
│   ├── setup_env.ps1          # Create .venv, install requirements.txt, copy .env
│   └── start_prod.ps1         # Start uvicorn server via run.py
├── tests/                     # Pytest integration suite
├── requirements.txt           # Backend runtime dependencies
├── requirements-dev.txt       # Runtime + test dependencies
├── pyproject.toml             # Metadata & pytest configuration
├── .env.example               # Production environment template
└── run.py                     # Native server entrypoint
```

## Setup & Run (No Docker)

```powershell
cd backend
.\scripts\setup_env.ps1
.\scripts\start_prod.ps1
```

Or manually:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python run.py
```

## Console Output When a Cron Job Hits `/health`

Every `GET`, `HEAD`, or `POST` call from your cron tool prints immediately in the server console:

```text
[2026-12-08 23:33:05] [INFO] CRONJOB RECEIVED (#1) | method=GET | path=/health | client=127.0.0.1 | agent=cron-job.org/1.0 | status=200 OK | uptime=14.20s
```

If your cron tool passes query parameters (e.g. `/health?job=nightly&status=ok`) or a JSON `POST` body, the payload is printed in the console and included in `last_cron_ping` inside the `/health` JSON response. Set `LOG_FORMAT=json` in `.env` if you prefer single-line JSON logs.

## Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` / `HEAD` / `POST` | `/health` | Logs cron receipt to console and returns `200 OK` JSON with `cron_pings_received` & `last_cron_ping` |
| `GET` | `/` | Returns service metadata and endpoint index |

## Testing

```powershell
cd backend
pip install -r requirements-dev.txt
pytest
```
