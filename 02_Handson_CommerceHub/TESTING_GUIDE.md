# CommerceHub API Testing Guide

## Overview
This document provides step-by-step instructions for testing the CommerceHub Order Management API.

## Prerequisites
- Python 3.8+
- Virtual environment activated: `source venv/bin/activate`
- Dependencies installed: `pip install -r requirements.txt`

## Part 1: Unit Tests

### Running Tests
Execute the test suite from the project root:
```bash
python -m pytest -q
```

### Expected Output
```
..                                                                       [100%]
2 passed in 0.10s
```

### Test Coverage
1. **test_calculate_total**: Verifies order total calculation (120.0 for Notebook + Pen)
2. **test_create_and_list_order**: Verifies order creation, persistence, and ID assignment

---

## Part 2: Starting the API Server

### Launch the Server
```bash
uvicorn app.main:app --reload
```

### Expected Output
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

### Access Points
- **API Docs (Swagger UI)**: http://127.0.0.1:8000/docs
- **Alternative Docs (ReDoc)**: http://127.0.0.1:8000/redoc

---

## Part 3: API Endpoint Testing

### 3.1 Health Check

**Endpoint**: `GET /health`

**Command**:
```bash
curl -s http://127.0.0.1:8000/health | python3 -m json.tool
```

**Expected Response** (HTTP 200):
```json
{
  "status": "healthy"
}
```

---

### 3.2 Create Order (Valid Request)

**Endpoint**: `POST /orders`

**Command**:
```bash
curl -s -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Anu",
    "items": [
      {"name": "Notebook", "quantity": 2, "unit_price": 50},
      {"name": "Pen", "quantity": 1, "unit_price": 20}
    ]
  }' | python3 -m json.tool
```

**Expected Response** (HTTP 201):
```json
{
  "order_id": 1,
  "customer_name": "Anu",
  "items": [
    {
      "name": "Notebook",
      "quantity": 2,
      "unit_price": 50.0
    },
    {
      "name": "Pen",
      "quantity": 1,
      "unit_price": 20.0
    }
  ],
  "total": 120.0
}
```

**Verification Points**:
- Status code is 201 (Created)
- order_id is assigned (1 for first order)
- total equals 120.0 (2×50 + 1×20)
- customer_name and items are preserved

---

### 3.3 List Orders

**Endpoint**: `GET /orders`

**Command**:
```bash
curl -s http://127.0.0.1:8000/orders | python3 -m json.tool
```

**Expected Response** (HTTP 200):
```json
[
  {
    "order_id": 1,
    "customer_name": "Anu",
    "items": [
      {
        "name": "Notebook",
        "quantity": 2,
        "unit_price": 50.0
      },
      {
        "name": "Pen",
        "quantity": 1,
        "unit_price": 20.0
      }
    ],
    "total": 120.0
  }
]
```

**Verification Points**:
- Status code is 200 (OK)
- Order created in section 3.2 appears in the list
- All order fields are preserved

---

### 3.4 Validation Test: Invalid Quantity (Quantity = 0)

**Endpoint**: `POST /orders`

**Command**:
```bash
curl -s -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Anu",
    "items": [
      {"name": "Notebook", "quantity": 0, "unit_price": 50}
    ]
  }'
```

**Expected Response** (HTTP 422):
```json
{
  "detail": [
    {
      "type": "greater_than",
      "loc": ["body", "items", 0, "quantity"],
      "msg": "Input should be greater than 0",
      "input": 0,
      "ctx": {"gt": 0},
      "url": "https://errors.pydantic.dev/2.5/v/greater_than"
    }
  ]
}
```

**Verification Points**:
- Status code is 422 (Unprocessable Entity)
- Error message indicates quantity must be greater than 0
- No order is created for this request

---

### 3.5 Additional Validation Tests

#### Empty Customer Name
```bash
curl -s -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_name": "", "items": [{"name": "Item", "quantity": 1, "unit_price": 10}]}'
```
**Expected**: HTTP 422 with validation error

#### Negative Quantity
```bash
curl -s -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Test",
    "items": [{"name": "Item", "quantity": -1, "unit_price": 10}]
  }'
```
**Expected**: HTTP 422 with validation error

#### Negative Price
```bash
curl -s -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Test",
    "items": [{"name": "Item", "quantity": 1, "unit_price": -10}]
  }'
```
**Expected**: HTTP 422 with validation error

#### Empty Items List
```bash
curl -s -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_name": "Test", "items": []}'
```
**Expected**: HTTP 422 with validation error

---

## Part 4: Swagger UI Testing

### Access Swagger UI
1. Open browser and navigate to: http://127.0.0.1:8000/docs
2. You should see the interactive API documentation

### Test POST /orders via Swagger UI
1. Click on **POST /orders** to expand
2. Click **Try it out**
3. Replace the request body with:
   ```json
   {
     "customer_name": "Anu",
     "items": [
       {"name": "Notebook", "quantity": 2, "unit_price": 50},
       {"name": "Pen", "quantity": 1, "unit_price": 20}
     ]
   }
   ```
4. Click **Execute**
5. Verify:
   - Response code is 201
   - Response body contains order_id: 1
   - total is 120.0

### Test GET /orders via Swagger UI
1. Click on **GET /orders** to expand
2. Click **Try it out**
3. Click **Execute**
4. Verify:
   - Response code is 200
   - Response contains the order created above

### Test GET /health via Swagger UI
1. Click on **GET /health** to expand
2. Click **Try it out**
3. Click **Execute**
4. Verify:
   - Response code is 200
   - status is "healthy"

---

## Part 5: Architecture Verification

### 1. Single Responsibility Principle (SRP)
**Location**: `app/service.py` - `calculate_total()` method

Verify:
- The method only calculates totals
- It doesn't handle HTTP (that's in `app/main.py`)
- It doesn't handle storage (that's in `app/repository.py`)

### 2. Repository Pattern
**Location**: `app/repository.py`

Verify:
- `OrderRepository` Protocol defines the interface
- `InMemoryOrderRepository` implements the interface
- Order IDs auto-increment from 1

### 3. Dependency Injection
**Location**: `app/main.py` - `get_order_service()` function

Verify:
- Service is injected using `Depends(get_order_service)`
- Repository instance is shared across all requests
- Create an order, then GET /orders shows the same order

---

## Part 6: Complete Test Workflow

### Full Test Sequence
1. **Terminal 1**: Run unit tests
   ```bash
   python -m pytest -q
   # Expected: 2 passed
   ```

2. **Terminal 2**: Start API server
   ```bash
   uvicorn app.main:app --reload
   # Expected: Uvicorn running on http://127.0.0.1:8000
   ```

3. **Terminal 3**: Run API tests
   ```bash
   # Test health
   curl -s http://127.0.0.1:8000/health | python3 -m json.tool
   
   # Create order (Anu)
   curl -s -X POST http://127.0.0.1:8000/orders \
     -H "Content-Type: application/json" \
     -d '{
       "customer_name": "Anu",
       "items": [
         {"name": "Notebook", "quantity": 2, "unit_price": 50},
         {"name": "Pen", "quantity": 1, "unit_price": 20}
       ]
     }' | python3 -m json.tool
   
   # List orders
   curl -s http://127.0.0.1:8000/orders | python3 -m json.tool
   
   # Test invalid quantity
   curl -s -X POST http://127.0.0.1:8000/orders \
     -H "Content-Type: application/json" \
     -d '{
       "customer_name": "Anu",
       "items": [
         {"name": "Notebook", "quantity": 0, "unit_price": 50}
       ]
     }' | python3 -m json.tool
   ```

4. **Browser**: Visit http://127.0.0.1:8000/docs and test endpoints interactively

---

## Troubleshooting

### "Module not found" error
**Solution**: Ensure virtual environment is activated: `source venv/bin/activate`

### "Connection refused" when testing API
**Solution**: Ensure server is running in another terminal window

### Orders disappear after server restart
**Expected Behavior**: In-memory storage is cleared on restart. This is by design.

### HTTP 500 error
**Solution**: Check the server terminal for error details and stack trace

---

## Success Criteria

✅ Unit tests pass (2 passed)
✅ Health endpoint returns 200
✅ Create order returns 201 with correct total
✅ List orders returns 200 with created orders
✅ Invalid quantity returns 422
✅ Swagger UI accessible and functional
✅ All three layers (API, Service, Repository) are properly separated
