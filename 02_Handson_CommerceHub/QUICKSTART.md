# CommerceHub - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### 1. Setup Virtual Environment
```bash
cd /Users/krchoube/Kritika/02_Handson_CommerceHub
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Unit Tests
```bash
python -m pytest -q
```

**Expected Output:**
```
..                                                                       [100%]
2 passed in 0.10s
```

### 4. Start the API Server
```bash
uvicorn app.main:app --reload
```

**Expected Output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

### 5. Test the API
Open another terminal and run:

#### Health Check
```bash
curl http://127.0.0.1:8000/health
```

#### Create an Order
```bash
curl -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Anu",
    "items": [
      {"name": "Notebook", "quantity": 2, "unit_price": 50},
      {"name": "Pen", "quantity": 1, "unit_price": 20}
    ]
  }'
```

**Expected Response (HTTP 201):**
```json
{
  "order_id": 1,
  "customer_name": "Anu",
  "items": [
    {"name": "Notebook", "quantity": 2, "unit_price": 50.0},
    {"name": "Pen", "quantity": 1, "unit_price": 20.0}
  ],
  "total": 120.0
}
```

#### List Orders
```bash
curl http://127.0.0.1:8000/orders
```

---

## 🌐 Interactive Documentation

After starting the server, visit:
- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

You can test all endpoints directly from your browser!

---

## 📚 Documentation

- **[README.md](README.md)** - Project overview and features
- **[DESIGN_PATTERNS.md](DESIGN_PATTERNS.md)** - Architecture and design patterns explained
- **[TESTING_GUIDE.md](TESTING_GUIDE.md)** - Comprehensive testing guide

---

## 🏗️ Project Structure

```
02_Handson_CommerceHub/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI endpoints
│   ├── service.py        # Business logic
│   ├── models.py         # Pydantic models
│   └── repository.py     # Data persistence
├── tests/
│   ├── __init__.py
│   └── test_service.py   # Unit tests
├── requirements.txt      # Dependencies
└── README.md            # This file
```

---

## ✅ Key Features

✅ **Three-Layer Architecture** (API, Service, Repository)
✅ **Single Responsibility Principle** - Each class has one purpose
✅ **Repository Pattern** - Abstract storage behind interface
✅ **Dependency Injection** - Loose coupling via FastAPI Depends
✅ **Input Validation** - Pydantic validates all requests
✅ **Unit Tests** - Service layer tests with 100% passing
✅ **Interactive Docs** - Swagger UI for API exploration
✅ **In-Memory Storage** - Orders persist during server run

---

## 🔍 Architecture at a Glance

```
HTTP Request
     ↓
[API Layer - main.py] ← handles HTTP
     ↓
[Service Layer - service.py] ← calculates totals, creates orders
     ↓
[Repository Layer - repository.py] ← stores orders
     ↓
In-Memory Database
```

---

## 🧪 Test All Endpoints

```bash
# Terminal 1: Start server
uvicorn app.main:app --reload

# Terminal 2: Run these commands
# Test health
curl http://127.0.0.1:8000/health

# Create order
curl -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Anu","items":[{"name":"Notebook","quantity":2,"unit_price":50},{"name":"Pen","quantity":1,"unit_price":20}]}'

# List orders
curl http://127.0.0.1:8000/orders

# Test validation (should fail with HTTP 422)
curl -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Anu","items":[{"name":"Item","quantity":0,"unit_price":10}]}'
```

---

## 📝 Notes

- Orders are stored in memory and lost when server restarts
- Order IDs auto-increment starting from 1
- All validations are handled by Pydantic automatically
- The same OrderRepository instance is shared across all requests (using FastAPI dependency injection)

---

## 🎯 Learning Outcomes

After completing this hands-on project, you'll understand:

1. **SRP (Single Responsibility Principle)** - Each class has one reason to change
2. **Repository Pattern** - Abstract storage behind interfaces
3. **Dependency Injection** - Provide dependencies rather than creating them
4. **FastAPI Dependencies** - Using Depends() for injection
5. **Pydantic Validation** - Automatic request validation
6. **Layered Architecture** - Separating concerns across layers
7. **Unit Testing** - Testing business logic independently

---

## 🆘 Troubleshooting

**Q: "ModuleNotFoundError: No module named 'app'"**
A: Ensure virtual environment is activated: `source venv/bin/activate`

**Q: "Connection refused" when testing API**
A: Ensure server is running: `uvicorn app.main:app --reload`

**Q: Orders disappear after server restarts**
A: This is expected. Orders are stored in memory. Restart the server to see empty list.

**Q: HTTP 422 error when creating order**
A: Check your JSON for validation errors. Quantity must be > 0, price must be > 0, name must not be empty.

---

## 💡 Next Steps

1. ✅ Understand the three-layer architecture
2. ✅ Run all tests and explore the code
3. ✅ Test all endpoints via Swagger UI
4. ✅ Read [DESIGN_PATTERNS.md](DESIGN_PATTERNS.md) for deep dive
5. ✅ Modify the code and see how patterns help
6. ✅ Consider: How would you add a PostgreSQL implementation?

---

**Happy Learning! 🎓**
