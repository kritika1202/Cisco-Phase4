import os
import secrets
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Response, status
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, ConfigDict, Field
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException


load_dotenv()

DATABASE_CONFIG = {
    "host": os.environ["DB_HOST"],
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ["DB_USER"],
    "password": os.environ["DB_PASSWORD"],
    "database": os.environ["DB_NAME"],
    "connection_timeout": 5,
    "charset": "utf8mb4",
}

app = FastAPI(title="Employee CRUD Demo")
security = HTTPBasic()
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(STATIC_DIR / "index.html")


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(request, exception):
    if exception.status_code == status.HTTP_401_UNAUTHORIZED:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Invalid credentials"},
            headers={"WWW-Authenticate": "Basic"},
        )
    return await http_exception_handler(request, exception)


def get_database():
    connection = None
    try:
        connection = mysql.connector.connect(**DATABASE_CONFIG)
        yield connection
    except mysql.connector.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    finally:
        if connection is not None:
            connection.close()


@app.get("/health", include_in_schema=False)
def health(database=Depends(get_database)):
    with database.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return {"status": "ok", "database": "connected"}


def authenticate(
    credentials: HTTPBasicCredentials = Depends(security),
    database=Depends(get_database),
) -> str:
    with database.cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT username, password FROM users WHERE username = %s",
            (credentials.username,),
        )
        user = cursor.fetchone()

    username_matches = secrets.compare_digest(
        credentials.username.encode("utf-8"),
        (user["username"] if user else "").encode("utf-8"),
    )
    password_matches = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        (user["password"] if user else "").encode("utf-8"),
    )
    if not (user and username_matches and password_matches):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


class EmployeeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)


class Employee(EmployeeInput):
    id: int


employees = APIRouter(prefix="/employees", dependencies=[Depends(authenticate)])


def find_employee(employee_id: int, database):
    with database.cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT id, name, department FROM employees WHERE id = %s",
            (employee_id,),
        )
        employee = cursor.fetchone()
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@employees.get("", response_model=list[Employee])
def list_employees(database=Depends(get_database)):
    with database.cursor(dictionary=True) as cursor:
        cursor.execute("SELECT id, name, department FROM employees ORDER BY id")
        return cursor.fetchall()


@employees.get("/{employee_id}", response_model=Employee)
def get_employee(employee_id: int, database=Depends(get_database)):
    return find_employee(employee_id, database)


@employees.post("", response_model=Employee, status_code=201)
def create_employee(employee: EmployeeInput, database=Depends(get_database)):
    with database.cursor() as cursor:
        cursor.execute(
            "INSERT INTO employees (name, department) VALUES (%s, %s)",
            (employee.name, employee.department),
        )
        employee_id = cursor.lastrowid
    database.commit()
    return {"id": employee_id, **employee.model_dump()}


@employees.put("/{employee_id}", response_model=Employee)
def update_employee(
    employee_id: int, employee: EmployeeInput, database=Depends(get_database)
):
    find_employee(employee_id, database)
    with database.cursor() as cursor:
        cursor.execute(
            "UPDATE employees SET name = %s, department = %s WHERE id = %s",
            (employee.name, employee.department, employee_id),
        )
    database.commit()
    return {"id": employee_id, **employee.model_dump()}


@employees.delete("/{employee_id}", status_code=204)
def delete_employee(employee_id: int, database=Depends(get_database)):
    with database.cursor() as cursor:
        cursor.execute("DELETE FROM employees WHERE id = %s", (employee_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Employee not found")
    database.commit()
    return Response(status_code=204)


app.include_router(employees)