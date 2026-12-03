"""Department Service - the ONLY service that owns and accesses the departments database."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from pymongo import AsyncMongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
DB_NAME = os.getenv("DEPARTMENT_DB_NAME", "department_db")

client: AsyncMongoClient = AsyncMongoClient(MONGO_URI)
db = client[DB_NAME]


async def next_id() -> int:
    # Atomic counter keeps integer ids so the API contract stays the same.
    doc = await db.counters.find_one_and_update(
        {"_id": "departments"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return doc["seq"]


def to_out(doc: dict) -> dict:
    return {"id": doc["_id"], "name": doc["name"], "location": doc["location"]}


async def init_db() -> None:
    await db.departments.create_index("name", unique=True)
    if await db.departments.count_documents({}) == 0:
        for name, location in [("Engineering", "Bangalore"), ("HR", "Pune"), ("Sales", "Mumbai")]:
            await db.departments.insert_one({"_id": await next_id(), "name": name, "location": location})


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await client.close()


app = FastAPI(title="Department Service", lifespan=lifespan)


class DepartmentIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=100)


class DepartmentOut(DepartmentIn):
    id: int


@app.get("/departments", response_model=list[DepartmentOut])
async def list_departments():
    return [to_out(d) async for d in db.departments.find().sort("_id")]


@app.get("/departments/{dept_id}", response_model=DepartmentOut)
async def get_department(dept_id: int):
    doc = await db.departments.find_one({"_id": dept_id})
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found")
    return to_out(doc)


@app.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
async def create_department(dept: DepartmentIn):
    if await db.departments.find_one({"name": dept.name}):
        raise HTTPException(status.HTTP_409_CONFLICT, "Department name already exists")
    doc = {"_id": await next_id(), **dept.model_dump()}
    try:
        await db.departments.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Department name already exists")
    return to_out(doc)
