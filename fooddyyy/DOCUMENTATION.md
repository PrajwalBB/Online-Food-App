# Fooddyyy - Project Documentation

---

## 1. Project Overview

Fooddyyy is a food delivery web application built using a **microservices architecture**.
Each feature (restaurants, cart, orders) runs as an independent service.
The frontend never talks to individual services directly — everything goes through a central **API Gateway**.

---

## 2. Tech Stack

| Layer        | Technology                        |
|--------------|-----------------------------------|
| Frontend     | React 18 + Vite + Tailwind CSS    |
| Gateway      | FastAPI + Uvicorn (Python)        |
| Restaurant   | FastAPI + SQLite (Python)         |
| Cart         | FastAPI + SQLite (Python)         |
| Order        | FastAPI + SQLAlchemy + SQLite     |
| HTTP Client  | httpx (service-to-service calls)  |
| Database     | SQLite (per service)              |

---

## 3. Architecture

```
┌─────────────────────────────────────────────────────┐
│              React Frontend (Port 5173)              │
│         Vite Dev Server + Tailwind CSS               │
└─────────────────────┬───────────────────────────────┘
                      │  HTTP API Calls
                      ▼
┌─────────────────────────────────────────────────────┐
│              API Gateway (Port 8001)                 │
│              gateway-fixed.py                        │
│   - Single entry point for all frontend requests     │
│   - Routes requests to correct microservice          │
│   - Validates request models (Pydantic)              │
│   - Handles CORS                                     │
└────────┬──────────────┬──────────────┬──────────────┘
         │              │              │
         ▼              ▼              ▼
┌──────────────┐ ┌────────────┐ ┌────────────────────┐
│  Restaurant  │ │    Cart    │ │    Order Service    │
│  Port 8002   │ │  Port 8003 │ │     Port 8004       │
│  main.py     │ │  main.py   │ │   main_fixed.py     │
│  restaurant  │ │  cart.db   │ │   orders.db         │
│  .db         │ │            │ │   SQLAlchemy ORM    │
└──────────────┘ └────────────┘ └──────────┬─────────┘
                                            │
                                            │ Direct internal call
                                            ▼
                                    ┌────────────┐
                                    │    Cart    │
                                    │  Port 8003 │
                                    │ (get cart  │
                                    │  on order) │
                                    └────────────┘
```

---

## 4. Services & Ports

| Service        | Port | File                              | Database       |
|----------------|------|-----------------------------------|----------------|
| React Frontend | 5173 | src/App.jsx                       | -              |
| API Gateway    | 8001 | backend/gateway/gateway-fixed.py  | -              |
| Restaurant     | 8002 | backend/restaurant/main.py        | restaurant.db  |
| Cart           | 8003 | backend/cart/main.py              | cart.db        |
| Order          | 8004 | backend/order/main_fixed.py       | orders.db      |

---

## 5. API Gateway — How It Works

**File:** `backend/gateway/gateway-fixed.py`

The gateway is the **only service the frontend talks to**.
It receives all requests, validates them using Pydantic models, and forwards them to the correct microservice using `httpx`.

### Gateway Routes

| Method | Route                      | Forwards To                              | Description              |
|--------|----------------------------|------------------------------------------|--------------------------|
| GET    | /restaurants               | http://localhost:8002/restaurants        | List all restaurants     |
| GET    | /menu/{restaurant_id}      | http://localhost:8002/menu/{id}          | Get menu for restaurant  |
| GET    | /cart?user_id=             | http://localhost:8003/cart               | Get user's cart          |
| POST   | /cart/add                  | http://localhost:8003/cart/add           | Add item to cart         |
| POST   | /cart/update               | http://localhost:8003/cart/update        | Update item quantity     |
| POST   | /cart/delete               | http://localhost:8003/cart/delete        | Remove item from cart    |
| POST   | /cart/clear                | http://localhost:8003/cart/clear         | Clear entire cart        |
| POST   | /orders/create             | http://localhost:8004/orders/create      | Place an order           |
| GET    | /orders?user_id=           | http://localhost:8004/orders             | Get order history        |
| GET    | /orders/{order_id}         | http://localhost:8004/orders/{id}        | Get single order         |
| POST   | /orders/{order_id}/advance | http://localhost:8004/orders/{id}/advance| Advance order status     |
| POST   | /orders/{order_id}/cancel  | http://localhost:8004/orders/{id}/cancel | Cancel order             |
| GET    | /promo/{code}              | Handled in gateway itself                | Validate promo code      |

### Promo Codes (handled in gateway)

| Code    | Discount |
|---------|----------|
| SAVE10  | 10% off  |
| SAVE20  | 20% off  |
| HALFOFF | 50% off  |

---

## 6. Microservice API Reference

### Restaurant Service (Port 8002)

| Method | Route                  | Description                  |
|--------|------------------------|------------------------------|
| GET    | /restaurants           | Returns all restaurants      |
| GET    | /menu/{restaurant_id}  | Returns menu items           |

**Response - /restaurants:**
```json
{
  "restaurants": [
    {
      "id": 1,
      "name": "Pizza Palace",
      "description": "Best pizzas in town",
      "delivery_time": "30-40 mins",
      "image": "🍕"
    }
  ]
}
```

---

### Cart Service (Port 8003)

| Method | Route         | Description           |
|--------|---------------|-----------------------|
| GET    | /cart         | Get cart by user_id   |
| POST   | /cart/add     | Add item to cart      |
| POST   | /cart/update  | Update quantity       |
| POST   | /cart/delete  | Delete one item       |
| POST   | /cart/clear   | Clear full cart       |

**Request - /cart/add:**
```json
{
  "user_id": "user123",
  "item": {
    "item_id": 1,
    "quantity": 2,
    "price": 12.99,
    "name": "Margherita Pizza",
    "restaurant_name": "Pizza Palace"
  }
}
```

**Response:**
```json
{
  "cart": [
    {
      "item_id": 1,
      "quantity": 2,
      "price": 12.99,
      "name": "Margherita Pizza",
      "restaurant_name": "Pizza Palace"
    }
  ]
}
```

---

### Order Service (Port 8004)

| Method | Route                      | Description           |
|--------|----------------------------|-----------------------|
| POST   | /orders/create             | Create order from cart|
| GET    | /orders?user_id=           | Get all user orders   |
| GET    | /orders/{id}               | Get single order      |
| POST   | /orders/{id}/advance       | Advance order status  |
| POST   | /orders/{id}/cancel        | Cancel order          |

**Request - /orders/create:**
```json
{
  "user_id": "user123",
  "promo_code": "SAVE10",
  "restaurant_name": "Pizza Palace"
}
```

**Response:**
```json
{
  "id": 1,
  "status": "pending",
  "total_price": 23.38,
  "items": "[{\"name\": \"Margherita\", \"quantity\": 2, \"price\": 12.99}]",
  "created_at": "2025-01-01 12:00:00"
}
```

**Order Status Flow:**
```
pending → confirmed → preparing → delivered
                                       ↑
                    cancelled (from any step except delivered)
```

---

## 7. Service-to-Service Communication

The **Order Service** makes one direct internal call to the Cart Service:

```
Order Service (8004) → Cart Service (8003)
  - GET /cart?user_id=   → fetch cart items before creating order
  - POST /cart/clear     → clear cart after order is placed
```

All other inter-service communication goes through the Gateway.

---

## 8. Frontend → Gateway Communication

**File:** `frontend/fooddyyy-react/src/api.js`

The React frontend uses two functions for all API calls:

```js
apiGet('/restaurants')           // GET request
apiPost('/cart/add', { ... })    // POST request
```

Vite proxies all API calls from port 5173 to the gateway at port 8001:

```js
// vite.config.js
proxy: {
  '/restaurants': 'http://localhost:8001',
  '/menu':        'http://localhost:8001',
  '/cart':        'http://localhost:8001',
  '/orders':      'http://localhost:8001',
  '/promo':       'http://localhost:8001',
}
```

---

## 9. Database Structure

### cart.db (Cart Service)
| Column          | Type    |
|-----------------|---------|
| id              | INTEGER |
| user_id         | TEXT    |
| item_id         | INTEGER |
| quantity        | INTEGER |
| price           | REAL    |
| name            | TEXT    |
| restaurant_name | TEXT    |

### orders.db (Order Service)
| Column      | Type     |
|-------------|----------|
| id          | INTEGER  |
| user_id     | TEXT     |
| items       | TEXT (JSON) |
| status      | TEXT     |
| total_price | REAL     |
| created_at  | DATETIME |

---

## 10. Commands to Run the Project

Open **6 separate terminal windows** and run one command in each.

### Terminal 1 — Order Service
```bash
cd /d "C:\Users\SYS055\Desktop\fooddyyy\backend\order"
pip install -r requirements.txt
python main_fixed.py
```
Runs on: http://localhost:8004

---

### Terminal 2 — Restaurant Service
```bash
cd /d "C:\Users\SYS055\Desktop\fooddyyy\backend\restaurant"
pip install -r requirements.txt
python main.py
```
Runs on: http://localhost:8002

---

### Terminal 3 — Cart Service
```bash
cd /d "C:\Users\SYS055\Desktop\fooddyyy\backend\cart"
pip install -r requirements.txt
python main.py
```
Runs on: http://localhost:8003

---

### Terminal 4 — Profile Service
```bash
cd /d "C:\Users\SYS055\Desktop\fooddyyy\backend\profile"
pip install -r requirements.txt
python main.py
```
Runs on: http://localhost:8005

---

### Terminal 5 — API Gateway
```bash
cd /d "C:\Users\SYS055\Desktop\fooddyyy\backend\gateway"
pip install -r requirements.txt
python gateway-fixed.py
```
Runs on: http://localhost:8001

---

### Terminal 6 — React Frontend
```bash
cd /d "C:\Users\SYS055\Desktop\fooddyyy\frontend\fooddyyy-react"
npm install
npm run dev
```
Runs on: http://localhost:5173

---

## 11. Startup Order

Always start services in this order to avoid connection errors:

```
1. Restaurant Service  (8002)
2. Cart Service        (8003)
3. Order Service       (8004)
4. API Gateway         (8001)
5. React Frontend      (5173)
```

---

## 12. Folder Structure

```
fooddyyy/
├── backend/
│   ├── gateway/
│   │   ├── gateway-fixed.py        ← API Gateway (main entry point)
│   │   └── complete-professional-ui.html  ← Legacy HTML UI
│   ├── restaurant/
│   │   ├── main.py                 ← Restaurant Service
│   │   └── restaurant.db
│   ├── cart/
│   │   ├── main.py                 ← Cart Service
│   │   └── cart.db
│   └── order/
│       ├── main_fixed.py           ← Order Service
│       ├── models.py               ← SQLAlchemy models
│       ├── schema.py               ← Pydantic request schemas
│       ├── database.py             ← DB connection
│       └── orders.db
└── frontend/
    └── fooddyyy-react/
        ├── src/
        │   ├── App.jsx             ← Main React component
        │   ├── api.js              ← API helper functions
        │   └── index.css           ← Tailwind CSS
        └── vite.config.js          ← Vite + proxy config
```

---

*Generated for Fooddyyy Project — Microservices Food Delivery App*
