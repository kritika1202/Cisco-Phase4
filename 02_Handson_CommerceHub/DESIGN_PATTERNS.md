# CommerceHub Architecture & Design Patterns

## Executive Summary

CommerceHub Order Management API v2.0 is a refactored version that demonstrates three key software design principles:

1. **Single Responsibility Principle (SRP)**
2. **Repository Pattern (Dependency Inversion)**
3. **Dependency Injection via FastAPI**

The refactoring preserves all user-facing API contracts (POST /orders, GET /orders, GET /health) while improving internal code organization, testability, and maintainability.

---

## Architecture Overview

### Three-Layer Architecture

```
┌─────────────────────────────────────────────┐
│          API Layer (main.py)                │
│    ✓ HTTP Request/Response Handling         │
│    ✓ Endpoint Routing                       │
│    ✓ Dependency Injection                   │
└──────────────────┬──────────────────────────┘
                   │ depends on
                   ▼
┌─────────────────────────────────────────────┐
│       Service Layer (service.py)            │
│    ✓ Business Logic                         │
│    ✓ Order Total Calculation (SRP)          │
│    ✓ Order Creation & Retrieval             │
└──────────────────┬──────────────────────────┘
                   │ depends on
                   ▼
┌─────────────────────────────────────────────┐
│    Repository Layer (repository.py)         │
│    ✓ Storage Interface (Protocol)           │
│    ✓ In-Memory Implementation               │
│    ✓ Order Persistence                      │
└─────────────────────────────────────────────┘
```

---

## Design Pattern 1: Single Responsibility Principle (SRP)

### What is SRP?
Each class or module should have only one reason to change. It should have a single, well-defined responsibility.

### How SRP is Applied in CommerceHub

#### Before Refactoring (Monolithic)
❌ One class might handle:
- HTTP request parsing
- Order total calculation
- Order storage
- Response formatting

#### After Refactoring (SRP)

**API Layer Responsibility**:
```python
# app/main.py
@app.post("/orders", status_code=201, response_model=OrderResponse)
def create_order(
    request: CreateOrderRequest,
    service: OrderService = Depends(get_order_service)
) -> OrderResponse:
    return service.create_order(request)
```
- **Only handles**: HTTP protocol, request routing, dependency injection
- **Never handles**: Business logic, storage, calculations

**Service Layer Responsibility**:
```python
# app/service.py - calculate_total() method
def calculate_total(self, items: List[Item]) -> float:
    total = 0.0
    for item in items:
        total += item.quantity * item.unit_price
    return total
```
- **Only handles**: Order business rules and calculations
- **Never handles**: HTTP, storage, response formatting

**Repository Layer Responsibility**:
```python
# app/repository.py - InMemoryOrderRepository
def save(self, order: Order) -> Order:
    order.order_id = self._next_id
    self._orders[self._next_id] = order
    self._next_id += 1
    return order
```
- **Only handles**: Data persistence
- **Never handles**: HTTP, business logic, calculations

### Benefits of SRP
✅ **Easier Testing**: Each layer can be tested independently
✅ **Maintainability**: Changes to business logic don't affect HTTP layer
✅ **Reusability**: Service layer can be used by other interfaces (CLI, webhooks, etc.)
✅ **Clear Separation**: Each class has one clear purpose

---

## Design Pattern 2: Repository Pattern (Dependency Inversion)

### What is the Repository Pattern?
The Repository Pattern abstracts data storage behind an interface. Instead of classes directly using a concrete storage implementation, they depend on an interface that any storage implementation can satisfy.

### How Repository Pattern is Implemented

#### Step 1: Define the Interface (Protocol)
```python
# app/repository.py
class OrderRepository(Protocol):
    """Protocol (interface) for order storage."""
    
    def save(self, order: Order) -> Order:
        """Save an order and return it with assigned ID."""
        ...
    
    def list_all(self) -> List[Order]:
        """Return all saved orders."""
        ...
```

**Why Protocol?** Python's Protocol is similar to Java/C# interfaces. It defines what methods a class must implement without inheriting from a base class.

#### Step 2: Implement the Interface
```python
# app/repository.py
class InMemoryOrderRepository:
    """In-memory implementation of OrderRepository."""
    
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
```

#### Step 3: Depend on the Interface, Not the Concrete Class
```python
# app/service.py - Service depends on OrderRepository Protocol
class OrderService:
    def __init__(self, repository: OrderRepository):
        self.repository = repository
    
    def create_order(self, request: CreateOrderRequest) -> OrderResponse:
        total = self.calculate_total(request.items)
        order = Order(...)
        saved_order = self.repository.save(order)  # Uses interface method
        return OrderResponse(...)
```

**Key Point**: The service doesn't create InMemoryOrderRepository. It receives it as a parameter. This is called dependency injection.

### Benefits of Repository Pattern

✅ **Swappable Implementations**: Can switch to PostgreSQL, MongoDB, Redis without changing service layer
   ```python
   # Could be replaced with:
   class PostgresOrderRepository(OrderRepository):
       # Saves to PostgreSQL
   
   class MongoOrderRepository(OrderRepository):
       # Saves to MongoDB
   ```

✅ **Testable**: Can inject a mock repository for testing
   ```python
   class MockOrderRepository:
       def save(self, order): ...
       def list_all(self): ...
   
   service = OrderService(MockOrderRepository())
   ```

✅ **Dependency Inversion**: Service depends on abstraction (Protocol), not concrete implementation

---

## Design Pattern 3: Dependency Injection

### What is Dependency Injection (DI)?
Dependency Injection means providing dependencies to a class rather than having the class create its own dependencies. This decouples classes from their dependencies.

### How Dependency Injection Works in CommerceHub

#### Without DI (Tightly Coupled - ❌ Bad)
```python
class OrderService:
    def __init__(self):
        # Service creates its own repository - TIGHTLY COUPLED
        self.repository = InMemoryOrderRepository()
```

**Problems**:
- Service is tightly coupled to InMemoryOrderRepository
- Cannot test with a mock repository
- Cannot switch to a different repository implementation
- Hard to understand what dependencies are needed

#### With DI (Loosely Coupled - ✅ Good)
```python
class OrderService:
    def __init__(self, repository: OrderRepository):
        # Service receives repository - LOOSELY COUPLED
        self.repository = repository
```

**Benefits**:
- Service is independent of implementation details
- Can inject any implementation of OrderRepository
- Easy to test with mock repositories
- Dependencies are explicit and clear

### FastAPI Dependency Injection

FastAPI provides built-in dependency injection using the `Depends()` function.

#### How It Works

1. **Define the Dependency**
   ```python
   # app/main.py
   def get_order_service() -> OrderService:
       """Dependency that provides OrderService."""
       return OrderService(repository)
   ```

2. **Inject into Endpoints**
   ```python
   # app/main.py
   @app.post("/orders", status_code=201, response_model=OrderResponse)
   def create_order(
       request: CreateOrderRequest,
       service: OrderService = Depends(get_order_service)  # Injected
   ) -> OrderResponse:
       return service.create_order(request)
   
   @app.get("/orders", response_model=list[OrderResponse])
   def list_orders(
       service: OrderService = Depends(get_order_service)  # Same instance
   ) -> list[OrderResponse]:
       return service.list_orders()
   ```

3. **Shared Instance**
   ```python
   # In-memory repository shared across all requests
   repository = InMemoryOrderRepository()  # Created once
   
   # Both endpoints get the same OrderService instance
   # Which uses the same repository instance
   # So orders created in POST /orders appear in GET /orders
   ```

### Benefits of Dependency Injection

✅ **Loose Coupling**: Classes don't create their dependencies
✅ **Testability**: Can inject mock dependencies for testing
✅ **Flexibility**: Easy to swap implementations
✅ **Maintainability**: Dependencies are explicit and clear
✅ **Shared State**: Same repository instance across endpoints

---

## Data Flow: Creating and Retrieving an Order

### Step 1: POST /orders Request
```
User Request
    ↓
{
  "customer_name": "Anu",
  "items": [
    {"name": "Notebook", "quantity": 2, "unit_price": 50},
    {"name": "Pen", "quantity": 1, "unit_price": 20}
  ]
}
```

### Step 2: API Layer (main.py) - HTTP Handling
```python
@app.post("/orders", status_code=201, response_model=OrderResponse)
def create_order(
    request: CreateOrderRequest,  # Pydantic validates JSON
    service: OrderService = Depends(get_order_service)  # DI
) -> OrderResponse:
    return service.create_order(request)
```
- Pydantic automatically validates the JSON
- FastAPI injects the OrderService
- API layer passes request to service

### Step 3: Service Layer (service.py) - Business Logic
```python
def create_order(self, request: CreateOrderRequest) -> OrderResponse:
    # SRP: Service calculates total (not API layer)
    total = self.calculate_total(request.items)
    
    order = Order(
        order_id=0,
        customer_name=request.customer_name,
        items=[item.model_dump() for item in request.items],
        total=total
    )
    
    # Service depends on Repository Protocol (not concrete class)
    saved_order = self.repository.save(order)
    
    return OrderResponse(
        order_id=saved_order.order_id,
        customer_name=saved_order.customer_name,
        items=request.items,
        total=saved_order.total
    )
```
- Calculates total: 2×50 + 1×20 = 120.0
- Creates Order object
- Calls repository.save() (depends on interface, not implementation)

### Step 4: Repository Layer (repository.py) - Persistence
```python
def save(self, order: Order) -> Order:
    order.order_id = self._next_id  # Assign ID
    self._orders[self._next_id] = order  # Store in memory
    self._next_id += 1  # Increment for next order
    return order
```
- Assigns order_id = 1 (first order)
- Stores order in in-memory dictionary
- Returns order with assigned ID

### Step 5: API Layer Returns Response
```python
OrderResponse(
    order_id=1,
    customer_name="Anu",
    items=[...],
    total=120.0
)
# FastAPI returns HTTP 201 with this response
```

### Step 6: GET /orders Request
```python
@app.get("/orders", response_model=list[OrderResponse])
def list_orders(
    service: OrderService = Depends(get_order_service)  # Same service
) -> list[OrderResponse]:
    return service.list_orders()
```

### Step 7: Service Layer - Retrieve Orders
```python
def list_orders(self) -> List[OrderResponse]:
    orders = self.repository.list_all()  # Get from repository
    return [
        OrderResponse(
            order_id=order.order_id,
            customer_name=order.customer_name,
            items=[Item(**item) for item in order.items],
            total=order.total
        )
        for order in orders
    ]
```

### Step 8: Repository Layer - Return All Orders
```python
def list_all(self) -> List[Order]:
    return list(self._orders.values())  # Return [order with id=1]
```

### Step 9: API Returns Response
```json
[
  {
    "order_id": 1,
    "customer_name": "Anu",
    "items": [...],
    "total": 120.0
  }
]
```

**Key Point**: The order created in Step 1 appears in Step 6 because they use the same repository instance (dependency injection).

---

## Code Files Map

| File | Responsibility | Design Patterns |
|------|---|---|
| `app/main.py` | HTTP endpoints, routing | Dependency Injection, FastAPI |
| `app/service.py` | Order business logic | Single Responsibility Principle |
| `app/repository.py` | Order persistence | Repository Pattern, Protocol |
| `app/models.py` | Pydantic data validation | Validation, Serialization |
| `tests/test_service.py` | Service layer testing | Unit Testing, Mocking |

---

## Validation & Error Handling

### Input Validation (Pydantic)
Pydantic automatically validates:
- ✅ customer_name: required, non-empty string
- ✅ items: required, at least one item
- ✅ item.quantity: required, must be > 0
- ✅ item.unit_price: required, must be > 0

### Error Response (HTTP 422)
```json
{
  "detail": [
    {
      "type": "greater_than",
      "loc": ["body", "items", 0, "quantity"],
      "msg": "Input should be greater than 0",
      "input": 0
    }
  ]
}
```

---

## Comparison: Before and After Refactoring

### Before (Monolithic)
```
❌ Single class handles HTTP, business logic, storage
❌ Hard to test business logic (requires HTTP mocking)
❌ Cannot reuse service with different storage
❌ Tight coupling between layers
❌ One reason to change = all functionality breaks
```

### After (Layered with Design Patterns)
```
✅ Each layer has single responsibility
✅ Easy to test each layer independently
✅ Can swap storage implementation without changing service
✅ Loose coupling between layers (via protocols)
✅ Change one layer = other layers unaffected
✅ Dependencies clearly injected
✅ Shared state via dependency injection
```

---

## Running the Application

### Start Server
```bash
uvicorn app.main:app --reload
```

### Run Tests
```bash
python -m pytest -q
```

### Test API
```bash
# Create order
curl -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Anu","items":[{"name":"Notebook","quantity":2,"unit_price":50}]}'

# List orders
curl http://127.0.0.1:8000/orders

# Health check
curl http://127.0.0.1:8000/health
```

### Browse API Documentation
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

---

## Summary

CommerceHub demonstrates three essential software design principles:

1. **SRP**: Each layer has one responsibility
   - API layer: HTTP handling
   - Service layer: Business logic
   - Repository layer: Persistence

2. **Repository Pattern**: Data access abstraction
   - Protocol defines interface
   - Implementation is swappable
   - Enables testing with mocks

3. **Dependency Injection**: Loose coupling
   - Classes receive dependencies
   - FastAPI injects via Depends()
   - Shared instances across endpoints

These patterns make the code more maintainable, testable, and flexible for future changes.
