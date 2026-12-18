# Business logic and order management
from typing import List
from app.models import Item, CreateOrderRequest, OrderResponse
from app.repository import Order, OrderRepository


class OrderService:
    """Service layer for order management.
    
    Implements business logic for creating and managing orders.
    Depends on OrderRepository Protocol for persistence.
    Single Responsibility: handles order business rules only.
    """
    
    def __init__(self, repository: OrderRepository):
        self.repository = repository
    
    def calculate_total(self, items: List[Item]) -> float:
        """Calculate the total price for an order.
        
        Single Responsibility Principle: This method handles
        one specific task - calculating order totals.
        
        Args:
            items: List of items in the order
            
        Returns:
            Total price as a float
        """
        total = 0.0
        for item in items:
            total += item.quantity * item.unit_price
        return total
    
    def create_order(self, request: CreateOrderRequest) -> OrderResponse:
        """Create a new order.
        
        Args:
            request: Order creation request with customer name and items
            
        Returns:
            OrderResponse with order_id, customer_name, items, and total
        """
        total = self.calculate_total(request.items)
        
        order = Order(
            order_id=0,  # Will be assigned by repository
            customer_name=request.customer_name,
            items=[item.model_dump() for item in request.items],
            total=total
        )
        
        saved_order = self.repository.save(order)
        
        return OrderResponse(
            order_id=saved_order.order_id,
            customer_name=saved_order.customer_name,
            items=request.items,
            total=saved_order.total
        )
    
    def list_orders(self) -> List[OrderResponse]:
        """Get all orders.
        
        Returns:
            List of OrderResponse objects
        """
        orders = self.repository.list_all()
        return [
            OrderResponse(
                order_id=order.order_id,
                customer_name=order.customer_name,
                items=[Item(**item) for item in order.items],
                total=order.total
            )
            for order in orders
        ]
