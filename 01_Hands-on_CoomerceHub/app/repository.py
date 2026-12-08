class OrderRepository:
    def __init__(self) -> None:
        self._orders: list[dict] = []
        self._next_order_id = 1

    def save(self, order: dict) -> dict:
        saved_order = {"order_id": self._next_order_id, **order}
        self._next_order_id += 1
        self._orders.append(saved_order)
        return saved_order

    def list_all(self) -> list[dict]:
        return list(self._orders)
