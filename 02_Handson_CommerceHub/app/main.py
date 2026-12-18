# FastAPI application and endpoints
from fastapi import FastAPI, Depends, status
from app.models import CreateOrderRequest, OrderResponse, HealthResponse
from app.service import OrderService
from app.repository import InMemoryOrderRepository

# Create FastAPI app
app = FastAPI(
    title="CommerceHub Order API",
    description="Order Management API with SOLID principles and design patterns",
    version="2.0"
)

# Create a single repository instance to share across all requests
repository = InMemoryOrderRepository()


def get_order_service() -> OrderService:
    """Dependency injection for OrderService.
    
    FastAPI calls this function to inject the service into endpoints.
    The same repository instance is shared across all requests.
    """
    return OrderService(repository)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Health check endpoint.
    
    Returns:
        Health status response
    """
    return HealthResponse(status="healthy")


@app.post("/orders", status_code=status.HTTP_201_CREATED, response_model=OrderResponse)
def create_order(
    request: CreateOrderRequest,
    service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    """Create a new order.
    
    Args:
        request: Order creation request
        service: Injected OrderService instance
        
    Returns:
        Created order with order_id and total
    """
    return service.create_order(request)


@app.get("/orders", response_model=list[OrderResponse])
def list_orders(service: OrderService = Depends(get_order_service)) -> list[OrderResponse]:
    """Get all orders.
    
    Args:
        service: Injected OrderService instance
        
    Returns:
        List of all orders
    """
    return service.list_orders()
