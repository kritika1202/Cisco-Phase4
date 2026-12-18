# Repository interface and implementation
from typing import List, Protocol
from dataclasses import dataclass


class Order:
    """Order data class."""
    def __init__(self, order_id: int, customer_name: str, items: List[dict], total: float):
        self.order_id = order_id
        self.customer_name = customer_name
        self.items = items
        self.total = total


class OrderRepository(Protocol):
    """Protocol (interface) for order storage.
    
    This defines the contract that any order storage implementation must follow.
    The service layer depends on this Protocol, not on concrete implementations.
    """
    
    def save(self, order: Order) -> Order:
        """Save an order and return it with assigned ID."""
        ...
    
    def list_all(self) -> List[Order]:
        """Return all saved orders."""
        ...


class InMemoryOrderRepository:
    """In-memory implementation of OrderRepository.
    
    Stores orders in memory using a dictionary.
    Order IDs auto-increment starting from 1.
    Data is cleared when the application restarts.
    """
    
    def __init__(self):
        self._orders: dict[int, Order] = {}
        self._next_id: int = 1
    
    def save(self, order: Order) -> Order:
        """Save an order with an auto-incremented ID."""
        order.order_id = self._next_id
        self._orders[self._next_id] = order
        self._next_id += 1
        return order
    
    def list_all(self) -> List[Order]:
        """Return all saved orders."""
        return list(self._orders.values())
