# Employee API

A simple FastAPI API that stores employees in a Python list. Data is lost when the server restarts and is not shared between processes. This is for local learning, not production.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Open the employee frontend at http://127.0.0.1:8000/

Open Swagger UI at http://127.0.0.1:8000/docs

Open the raw OpenAPI schema at http://127.0.0.1:8000/openapi.json

## Endpoints

Get all employees:

```bash
curl http://127.0.0.1:8000/employees/
```

Add an employee:

```bash
curl -X POST http://127.0.0.1:8000/employees/ \
  -H 'Content-Type: application/json' \
  -d '{"id": 1, "name": "Asha", "age": 28, "salary": 50000, "designation": "Developer"}'
```

Run the tests with `pytest -q`.
