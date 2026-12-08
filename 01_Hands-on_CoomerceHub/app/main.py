from fastapi import FastAPI, status

from app.models import OrderRequest, OrderResponse
from app.repository import OrderRepository
from app.service import OrderService

app = FastAPI(title="CommerceHub Order Management API")

repository = OrderRepository()
service = OrderService(repository)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(request: OrderRequest) -> OrderResponse:
    return service.create_order(request)


@app.get("/orders", response_model=list[OrderResponse])
def list_orders() -> list[OrderResponse]:
    return service.list_orders()
