from fastapi.testclient import TestClient

from app import app, employees


client = TestClient(app)


def setup_function():
    employees.clear()


def test_post_then_get_employee():
    employee = {"id": 1, "name": "Asha", "age": 28, "salary": 50000, "designation": "Developer"}

    response = client.post("/employees/", json=employee)

    assert response.status_code == 201
    assert response.json() == employee
    assert client.get("/employees/").json() == [employee]


def test_invalid_employee():
    response = client.post("/employees/", json={"id": 1})

    assert response.status_code == 422
    assert employees == []
