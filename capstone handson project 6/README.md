# NetPulse - Capstone Hands-on Project 6

A modular FastAPI device-monitoring exercise with SQLite persistence. The
simulated probe does not contact real devices.

## Setup and run

Requires Python 3.11 or newer. From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for Swagger UI. FastAPI generates
`/openapi.json` from the routes and Pydantic models.

To load the optional demo inventory and start the dashboard in another terminal:

```bash
python seed.py
cd frontend
npm ci
npm run build
npm run dev
```

Open the Vite URL printed in the terminal. The development proxy forwards
`/devices` to the backend on port 8000. Running `seed.py` again skips existing
demo IDs, names, or IP addresses without overwriting existing records.

Use **Add device** to register a device with its required ID, name, type,
IPv4 address, and status. Search and status/type filters combine on the server;
the summary cards always reflect the complete inventory. Clear filters restores
the full list.

The application creates `netpulse.db` in the current working directory on
startup. Devices and alerts persist across restarts. The database is ignored by
Git; tests and the CRUD demonstration use separate temporary databases.

## API walkthrough

1. POST `/devices` with:

   ```json
   {
     "device_id": "RTR-101",
     "name": "Branch Router",
     "device_type": "router",
     "ip_address": "192.168.10.1",
     "status": "online"
   }
   ```

2. PATCH `/devices/RTR-101/status` with `{"status": "offline"}` twice.
3. GET `/alerts` returns exactly one alert. A later online-to-offline
   transition creates a new alert.

GET `/devices` lists devices; GET `/devices/{device_id}` retrieves one; GET
`/health` returns `{"status": "ok"}`. Duplicate IDs return 409, unknown IDs
return 404, and invalid input returns 422.

The list endpoint accepts optional `status`, `device_type`, `search`, `limit`
(1–100), and `offset` (0 or greater). It sorts by ID before pagination; without
pagination it returns all records, and offset alone uses a page size of 10.

GET `/devices/summary` reports totals, status counts, and sorted unique device
types. GET `/devices/{device_id}/probe` waits briefly and
returns a simulated result without contacting a device or changing its status.
Compare sequential and concurrent simulated probes with:

```bash
python -m examples.async_probe_demo
```

For a separate temporary-database demonstration of create, read, update and
delete, run `python -m examples.sqlite_crud_demo`. There is no public DELETE
endpoint.

## Architecture

The routes handle HTTP requests, while application-level handlers map domain
errors to HTTP responses. The service applies device and transition rules.
The SQLAlchemy repository implements the same repository protocol, and the
event hook records offline alerts. A request-scoped session commits after a
successful request and rolls back on failure, so an offline status update and
its alert are saved together. SQLite writers are serialized when a write
request begins to avoid duplicate alerts for concurrent status updates.

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports
async endpoints such as the simulated probe, unlike the older synchronous WSGI
interface. The probe's database lookup runs in a synchronous dependency on the
thread pool before the asynchronous wait, rather than blocking the event loop.

## Submission evidence

Application events are JSON logs with `event`, `level`, `timestamp`, and
`request_id`. A request ID identifies one HTTP request; `device_id` identifies
the affected device. INFO records normal operations, WARNING records domain
errors, and ERROR records unexpected failures. Supply a safe 1–64 character
`X-Request-ID` (letters, digits, `_`, `-`) or the server generates one.

Never log request bodies, passwords, tokens, or personal data. Top-level
`password`, `token`, `api_key`, `authorization`, and `secret` fields are
redacted as a last resort; nested values are not automatically protected.

Evidence is in `evidence/hands-on-6/`. To find the latest commit, run
`git log -1 --format=%H -- .` from this folder.
