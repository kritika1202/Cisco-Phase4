# Fullstack Security Project

A full-stack employee CRUD demo built with FastAPI, MySQL, and vanilla JavaScript.
It uses HTTP Basic authentication for the learning exercise.
All application code is in `main.py`. Each request checks the supplied username
and plaintext password against the MySQL `users` table. There is no JWT or
password hashing, as required for this learning exercise.

## Current Local Setup

MySQL 8 is installed and running in this workspace's environment. The
`employee_demo` database, `users` and `employees` tables, restricted
`employee_app` database account, demo API user, and three sample employees have
already been created. `.env` is configured for that local database.

Use API username `demo` and password `local-demo-password` in Swagger's
**Authorize** dialog. These are local learning credentials only. Do not rerun
the database creation SQL below against this existing setup; it is provided
for setting up a fresh environment. Authentication and the full CRUD cycle
have been verified against the real MySQL database.

## Full-Stack Quick Start

Use Python 3.10 or newer and a running MySQL 8 server.

```bash
make setup
make db-init
make run
```

`make db-init` creates the demo database, account, tables, and sample records.
It prompts for your MySQL administrative password. Open
http://127.0.0.1:8000/ after the server starts. Use `make health` and
`make api` to verify the database and API.

## Python Setup

The quick start commands install dependencies into `.venv`. To set it up
manually instead:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## MySQL Setup

Install and start MySQL 8 or newer if it is not already available. This project
does not install a database server or automatically create tables. Connect with
an administrative MySQL account:

```bash
mysql -u root -p
```

Run the following SQL for a new demo database. Replace the database password
placeholder with your own password before running it:

```sql
CREATE DATABASE employee_demo CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;

CREATE USER 'employee_app'@'127.0.0.1'
	IDENTIFIED BY 'replace-with-your-database-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON employee_demo.*
	TO 'employee_app'@'127.0.0.1';

USE employee_demo;

CREATE TABLE users (
	id INT AUTO_INCREMENT PRIMARY KEY,
	username VARCHAR(100) NOT NULL UNIQUE,
	password VARCHAR(255) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE employees (
	id INT AUTO_INCREMENT PRIMARY KEY,
	name VARCHAR(100) NOT NULL,
	department VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

INSERT INTO users (username, password)
VALUES ('demo', 'local-demo-password');

INSERT INTO employees (name, department) VALUES
	('Alex Morgan', 'Engineering'),
	('Sam Rivera', 'Human Resources'),
	('Taylor Lee', 'Finance');
```

The database login (`employee_app`) and API login (`demo`) are separate.
The sample API password is for local learning only; choose your own when needed.
If these database names already exist, use a fresh database name and adjust the
SQL and configuration rather than deleting existing data.

## Configuration

Edit the supplied `.env` file to match your MySQL connection:

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=employee_app
DB_PASSWORD=replace-with-your-database-password
DB_NAME=employee_demo
```

Use the same database password as in `CREATE USER`. Quote the value if it
contains spaces or `#`. Existing terminal environment variables take precedence
over `.env`; restart the app after changing database configuration.
The `.env` file is excluded from Git. API credentials are stored in the `users`
table, not in `.env`. The old `BASIC_AUTH_USERNAME` and `BASIC_AUTH_PASSWORD`
variables are no longer used.

## Run And Try

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ to use the employee directory. Sign in with a
username and password already present in the `users` table. There is no public
signup form; an administrator must add accounts to that table. With the sample
SQL, the login is `demo` and `local-demo-password`. Credentials stay in browser
memory and are cleared when you log out or reload the page.

The interactive API reference remains available at http://127.0.0.1:8000/docs.
Click **Authorize** there and enter the same registered account credentials.

| Method | Path | Purpose | Success |
| --- | --- | --- | --- |
| GET | `/employees` | List employees | 200 |
| GET | `/employees/{employee_id}` | Read one employee | 200 |
| POST | `/employees` | Create an employee | 201 |
| PUT | `/employees/{employee_id}` | Replace name and department | 200 |
| DELETE | `/employees/{employee_id}` | Delete an employee | 204, no body |

POST and PUT require both fields:

```json
{"name": "Jamie Chen", "department": "Engineering"}
```

Names and departments must be nonempty and at most 100 characters. Invalid
input returns `422`; an unknown employee ID returns `404`.

You can also list employees with curl, which prompts for the API password:

```bash
curl --user demo http://127.0.0.1:8000/employees
```

To create an employee:

```bash
curl --user demo -X POST http://127.0.0.1:8000/employees \
  -H 'Content-Type: application/json' \
  -d '{"name":"Jamie Chen","department":"Engineering"}'
```

Missing, malformed, or invalid credentials return `401 Unauthorized` with
`{"detail":"Invalid credentials"}` and `WWW-Authenticate: Basic`. All CRUD
routes share the same authentication dependency. Passwords are compared with
`secrets.compare_digest`, and SQL values use parameters rather than string
interpolation. Changes to the `users` table take effect on the next request.

A `503 Database unavailable` response means the app could not connect to MySQL
or run a query. Check that MySQL is running, `.env` matches the database login,
and the tables and grants above exist. Without a running, configured MySQL
server, authenticated CRUD requests cannot succeed.

## Security Notes

Plaintext password storage is deliberately used for this exercise and is not
safe for production. Production apps should hash passwords and use HTTPS.
HTTP Basic encodes credentials but does not encrypt them. Every valid API user
has access to all employees; roles, user management, and rate limiting are not
included. `--reload` is for development only.