# Unit tests for OrderService
import pytest
from app.models import Item, CreateOrderRequest
from app.service import OrderService
from app.repository import InMemoryOrderRepository


@pytest.fixture
def repository():
    """Create a fresh repository for each test."""
    return InMemoryOrderRepository()


@pytest.fixture
def service(repository):
    """Create a service with the test repository."""
    return OrderService(repository)


def test_calculate_total(service):
    """Test that calculate_total correctly computes order totals.
    
    Verifies Single Responsibility Principle:
    The service's only responsibility for this calculation is math.
    """
    items = [
        Item(name="Notebook", quantity=2, unit_price=50),
        Item(name="Pen", quantity=1, unit_price=20)
    ]
    total = service.calculate_total(items)
    assert total == 120.0, "Order total should be 120.0 (2*50 + 1*20)"


def test_create_and_list_order(service):
    """Test that an order can be created and then listed.
    
    Verifies:
    - Repository Pattern: Service uses repository abstraction
    - Dependency Injection: Service receives repository
    - Order persistence: Created orders appear in list
    - Auto-increment IDs: Order IDs start at 1
    """
    request = CreateOrderRequest(
        customer_name="Anu",
        items=[
            Item(name="Notebook", quantity=2, unit_price=50),
            Item(name="Pen", quantity=1, unit_price=20)
        ]
    )
    
    # Create order
    response = service.create_order(request)
    assert response.order_id == 1, "First order should have ID 1"
    assert response.customer_name == "Anu"
    assert response.total == 120.0
    
    # List orders
    orders = service.list_orders()
    assert len(orders) == 1, "Should have one order after creation"
    assert orders[0].order_id == 1
    assert orders[0].customer_name == "Anu"
    assert orders[0].total == 120.0
