.PHONY: setup db-init db-check run health api

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt

db-init:
	bash scripts/setup-db.sh

db-check:
	mysql -h 127.0.0.1 -P 3306 -u employee_app -plocal-demo-database-password -D employee_demo -e "SELECT 1"

run:
	.venv/bin/uvicorn main:app --reload --host 127.0.0.1 --port 8000

health:
	curl --fail --max-time 5 http://127.0.0.1:8000/health

api:
	curl --fail --max-time 5 --user demo:local-demo-password http://127.0.0.1:8000/employees
