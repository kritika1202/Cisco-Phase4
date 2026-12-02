# NetPulse

NetPulse is a device-status dashboard backed by FastAPI, SQLAlchemy, and SQLite. The React and TypeScript frontend reads live records from the API through Vite's `/devices` development proxy.

## Requirements

- Python 3.10 or newer
- Node.js 18 or newer and npm

## Backend setup

Run these commands from the project root on the Linux VM:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The database defaults to `./netpulse.db` in the project root. The API creates its tables when it starts. To insert the demo inventory, run:

```bash
python -m scripts.seed_devices
```

Seeding is safe to repeat: existing rows with a demo IP address are skipped and are not changed.

Start the API from the project root:

```bash
uvicorn app.main:app --reload
```

API: <http://127.0.0.1:8000/devices>  
Interactive API documentation: <http://127.0.0.1:8000/docs>

Set `NETPULSE_DATABASE_URL` to use another SQLAlchemy database URL. Tests always create temporary SQLite databases and never use `netpulse.db`.

## Frontend setup

In a second terminal, from the project root:

```bash
npm --prefix frontend install
npm --prefix frontend run dev
```

Dashboard: <http://localhost:5173>

The Vite server proxies `/devices` to `http://127.0.0.1:8000`, so start the API before opening the dashboard.

## Tests and production build

From the project root:

```bash
.venv/bin/python -m pytest -q
npm --prefix frontend run build
```

## API behavior

`POST /devices` registers a device with a JSON body containing `name`, `device_type`, `ip_address`, and `status`. The server generates the UUID; clients must not send an ID. Names are trimmed and must contain 1–120 characters, IP addresses must be valid IPv4 or IPv6, device types are `router`, `switch`, or `server`, and statuses are `online` or `offline`. A successful registration returns HTTP 201 and the created device. Invalid fields return HTTP 422; an IP address already in use returns HTTP 409 with a descriptive message.

`GET /devices` supports optional `status` (`online` or `offline`), `device_type` (`router`, `switch`, or `server`), and case-insensitive `search` parameters. Search matches device names. `limit` must be between 1 and 100; `offset` must be zero or greater. Invalid values return HTTP 422.

Results are ordered by device ID before pagination. If neither `limit` nor `offset` is provided, all matching rows are returned. If `offset` is provided without `limit`, the API uses `DEFAULT_PAGE_SIZE = 20`. Responses include an `X-Request-ID` header; request method, path, status, duration, and request ID are logged by the API.

`GET /analytics/devices` returns device totals, counts grouped by type and status, total alerts, alert counts for every device (including devices with no alerts), devices with more than one alert, and the latest alert for each device ordered newest first. An empty database returns zero totals and empty result lists. The `alerts` table contains `id`, `device_id`, `message`, and `created_at`; it references `devices.id`. The endpoint is read-only.