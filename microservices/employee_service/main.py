"""Employee Service - has NO access to the departments database.

Every piece of department data is fetched from / written to the Department Service
over HTTP using httpx (GET and POST).
"""
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from pymongo import AsyncMongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

DEPARTMENT_SERVICE_URL = os.getenv("DEPARTMENT_SERVICE_URL", "http://127.0.0.1:8001")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
# Separate database from the Department Service; this service never reads department_db.
DB_NAME = os.getenv("EMPLOYEE_DB_NAME", "employee_db")

client: AsyncMongoClient = AsyncMongoClient(MONGO_URI)
db = client[DB_NAME]


async def next_id() -> int:
    doc = await db.counters.find_one_and_update(
        {"_id": "employees"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return doc["seq"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.employees.create_index("email", unique=True)
    app.state.http = httpx.AsyncClient(base_url=DEPARTMENT_SERVICE_URL, timeout=5.0)
    yield
    await app.state.http.aclose()
    await client.close()


app = FastAPI(title="Employee Service", lifespan=lifespan)


class DepartmentIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=100)


class Department(DepartmentIn):
    id: int


class EmployeeIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    department_id: int


class EmployeeOut(BaseModel):
    id: int
    name: str
    email: str
    department: Department


# ---------- httpx calls to Department Service ----------

def ensure_ok(resp: httpx.Response) -> None:
    if resp.is_error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Department service returned an error")


async def fetch_department(dept_id: int) -> dict:
    """GET a single department from the Department Service."""
    try:
        resp = await app.state.http.get(f"/departments/{dept_id}")
    except httpx.RequestError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Department service unavailable")
    if resp.status_code == 404:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Department {dept_id} not found")
    ensure_ok(resp)
    return resp.json()


async def fetch_all_departments() -> dict[int, dict]:
    """GET all departments in one call to avoid N+1 requests."""
    try:
        resp = await app.state.http.get("/departments")
    except httpx.RequestError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Department service unavailable")
    ensure_ok(resp)
    return {d["id"]: d for d in resp.json()}


async def post_department(dept: DepartmentIn) -> dict:
    """POST a new department to the Department Service."""
    try:
        resp = await app.state.http.post("/departments", json=dept.model_dump())
    except httpx.RequestError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Department service unavailable")
    if resp.status_code == 409:
        raise HTTPException(status.HTTP_409_CONFLICT, resp.json().get("detail"))
    ensure_ok(resp)
    return resp.json()


# ---------- Endpoints ----------

@app.get("/departments", response_model=list[Department])
async def list_departments():
    return list((await fetch_all_departments()).values())


@app.post("/departments", response_model=Department, status_code=status.HTTP_201_CREATED)
async def create_department(dept: DepartmentIn):
    return await post_department(dept)


@app.post("/employees", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
async def create_employee(emp: EmployeeIn):
    department = await fetch_department(emp.department_id)  # validate via GET
    if await db.employees.find_one({"email": emp.email}):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already exists")
    # Only department_id is stored; department details live in the other service.
    doc = {"_id": await next_id(), "name": emp.name, "email": emp.email, "department_id": emp.department_id}
    try:
        await db.employees.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already exists")
    return {"id": doc["_id"], "name": emp.name, "email": emp.email, "department": department}


@app.get("/employees", response_model=list[EmployeeOut])
async def list_employees():
    rows = [r async for r in db.employees.find().sort("_id")]
    departments = await fetch_all_departments()
    return [
        {
            "id": r["_id"],
            "name": r["name"],
            "email": r["email"],
            "department": departments.get(
                r["department_id"], {"id": r["department_id"], "name": "Unknown", "location": "Unknown"}
            ),
        }
        for r in rows
    ]


@app.get("/employees/{emp_id}", response_model=EmployeeOut)
async def get_employee(emp_id: int):
    row = await db.employees.find_one({"_id": emp_id})
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    department = await fetch_department(row["department_id"])
    return {"id": row["_id"], "name": row["name"], "email": row["email"], "department": department}
