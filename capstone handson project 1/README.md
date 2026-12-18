# NetPulse - Capstone Hands-on Project 1

A modular FastAPI device-monitoring exercise. It does not ping devices or use a
database. Devices and alerts are stored in memory and disappear on restart;
run a single server worker so all requests use the same in-memory state.

## Setup and run

Requires Python 3.9 or newer. From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for Swagger UI. FastAPI generates
`/openapi.json` from the routes and Pydantic models.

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

## Architecture

The routes translate HTTP requests and errors. The service applies device and
transition rules. The repository owns the in-memory data, and the event hook
records offline alerts. These components run together as one modular monolith.
The service depends on the repository protocol, so a future database-backed
repository can implement the same contract without changing the business rules.

## Submission evidence

The `evidence/` folder contains Swagger captures of the endpoints, registration,
offline update, and the single alert after two offline updates, plus pytest output.
