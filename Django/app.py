from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


app = FastAPI(
    title="Employee API",
    description="A simple employee API with Swagger documentation.",
    version="1.0.0",
    docs_url=None,
)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse("static/frontend/index.html")


@app.get("/docs", include_in_schema=False)
def custom_swagger_ui():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Employee API - Swagger UI",
        swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui/swagger-ui.css",
    )


class Employee(BaseModel):
    id: int
    name: str
    age: int
    salary: float
    designation: str


employees: list[Employee] = []


@app.get("/employees/", response_model=list[Employee])
def get_employees():
    return employees


@app.post("/employees/", response_model=Employee, status_code=201)
def create_employee(employee: Employee):
    employees.append(employee)
    return employee
