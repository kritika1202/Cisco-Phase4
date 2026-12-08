from app.models import OrderRequest, OrderResponse
from app.repository import OrderRepository


class OrderService:
    def __init__(self, repository: OrderRepository) -> None:
        self.repository = repository

    def create_order(self, request: OrderRequest) -> OrderResponse:
        total = round(
            sum(item.quantity * item.unit_price for item in request.items),
            2,
        )
        saved_order = self.repository.save(
            {
                "customer_name": request.customer_name,
                "items": [item.model_dump() for item in request.items],
                "total": total,
            }
        )
        return OrderResponse(**saved_order)

    def list_orders(self) -> list[OrderResponse]:
        return [OrderResponse(**order) for order in self.repository.list_all()]
