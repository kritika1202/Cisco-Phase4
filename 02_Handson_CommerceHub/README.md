# CommerceHub - SOLID and Design Patterns

## Overview
Refactored CommerceHub Order Management API using SOLID principles (Single Responsibility Principle), dependency inversion, repository contracts, and FastAPI dependency injection.

## Architecture
The application follows a three-layer architecture:

1. **API Layer** (`app/main.py`): Handles HTTP requests and responses
2. **Service Layer** (`app/service.py`): Contains business logic and order-total calculation
3. **Repository Layer** (`app/repository.py`): Handles data persistence

## Key Design Patterns Applied
- **Single Responsibility Principle (SRP)**: Each class has a single reason to change
  - API layer handles HTTP
  - Service layer handles order business rules
  - Repository layer handles storage
  
- **Repository Pattern**: Abstract storage behind an interface
  - `OrderRepository` Protocol defines the contract
  - `InMemoryOrderRepository` implements the contract
  
- **Dependency Injection**: FastAPI `Depends()` injects dependencies
  - Service receives repository through dependency injection
  - Repositories are shared across requests

## Project Structure
```
02_Handson_CommerceHub/
├── app/
│   ├── __init__.py
│   ├── main.py           # API endpoints and FastAPI app
│   ├── service.py        # Business logic and calculations
│   ├── models.py         # Pydantic models for requests/responses
│   └── repository.py     # Repository interface and implementation
├── tests/
│   ├── __init__.py
│   └── test_service.py   # Unit tests for service layer
├── requirements.txt      # Project dependencies
└── README.md            # This file
```

## Setup

### Prerequisites
- Python 3.8+
- pip

### Installation
1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

Start the server with:
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`

### Interactive API Documentation
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## API Endpoints

### Health Check
- **GET** `/health` - Returns application health status
  - Response: `{"status": "healthy"}`

### Create Order
- **POST** `/orders` - Create a new order
  - Request body:
    ```json
    {
      "customer_name": "Anu",
      "items": [
        {"name": "Notebook", "quantity": 2, "unit_price": 50},
        {"name": "Pen", "quantity": 1, "unit_price": 20}
      ]
    }
    ```
  - Response: HTTP 201
    ```json
    {
      "order_id": 1,
      "customer_name": "Anu",
      "items": [...],
      "total": 120.0
    }
    ```

### List Orders
- **GET** `/orders` - Retrieve all orders
  - Response: HTTP 200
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

## Testing

Run unit tests with:
```bash
python -m pytest -q
```

Tests verify:
- Order total calculation (SRP)
- Order persistence and retrieval (Repository Pattern)
- Dependency injection

## Key Implementation Details

### Single Responsibility Principle
The `calculate_total()` method in `OrderService` extracts order-total calculation:
- Service calculates totals based on items
- API layer only handles HTTP
- Repository only handles storage

### Repository Pattern
- `OrderRepository` Protocol defines the interface
- `InMemoryOrderRepository` implements storage in memory
- Service depends on the Protocol, not the concrete implementation
- Order IDs auto-increment from 1

### Dependency Injection
- FastAPI `Depends()` provides instances
- Repository is shared across all requests during server runtime
- In-memory data persists until server restart/reload

## Validation
- Customer name is required (non-empty string)
- Items list cannot be empty
- Each item must have:
  - `name`: non-empty string
  - `quantity`: positive integer (> 0)
  - `unit_price`: positive decimal (> 0)

Invalid requests return HTTP 422 with validation error details.

## Notes
- In-memory orders persist during one server run
- Orders are cleared when the server restarts or reloads
- The API maintains backward compatibility with Hands-on 01 responses
