# Fooddyyy - Food Ordering Platform

A full-stack food ordering platform with a customer-facing React app, restaurant dashboard, and microservices backend.

## Architecture

```
Port 5173 (Customer App)    Port 5174 (Restaurant Dashboard)
         |                              |
         v                              v
    +----------------------------------------+
    |   API Gateway (Port 8001)              |
    |   gateway-fixed.py  (httpx proxy)      |
    +-----+----------+----------+-----------+
          |          |          |           |
          v          v          v           v
    Restaurant   Cart      Order       Profile
    (8002)      (8003)    (8004)      (8005)
                                               \
                                                v
                                        PostgreSQL (5432)
                                        Database: fooddyyy
```

## Services

| Service  | Port | Description |
|----------|------|-------------|
| Gateway  | 8001 | API gateway — proxies all requests to backend services |
| Restaurant | 8002 | Restaurant CRUD, menu items, categories, add-ons, combos |
| Cart     | 8003 | Cart operations (add, update, delete, clear) |
| Order    | 8004 | Order creation, status advancement, cancellation |
| Profile  | 8005 | User profiles (name, mobile, addresses, payments, preferences) |
| Customer App | 5173 | React frontend for customers (ordering, cart, checkout, tracking) |
| Dashboard | 5174 | React frontend for restaurant owners (orders, menu, reports) |

## Tech Stack

- **Frontend**: React 19, Vite 8, Tailwind CSS v4, Leaflet maps, PWA
- **Backend**: FastAPI, SQLAlchemy, uvicorn
- **Database**: PostgreSQL (with SQLite available for dev)
- **Communication**: REST via API Gateway (httpx proxy)

## Features

### Customer App (`localhost:5173`)
- Restaurant listing with search, filters, sort, and veg toggle
- Menu browsing grouped by category with category-only popup navigation
- Item add-on selection before adding to cart
- Cart grouped by restaurant with quantity controls and swipe-to-delete
- Checkout flow: delivery/pickup, address selection, promo codes
- Live order tracking with status progress bar
- User profile with order history, addresses, payment methods
- PWA support (installable as mobile app)

### Restaurant Dashboard (`localhost:5174`)
- Live order management with sound alerts, status advancement, and bill slip printing
- Menu management: items, categories, add-ons, combos (CRUD + CSV bulk upload/export)
- Availability controls: individual item toggle, category cascade toggle, snooze timers
- Timing controls: custom start/end times per item/category with category-default fallback
- Reports: revenue & orders with daily/weekly/monthly/custom periods
- Restaurant profile editing with map-based address picker
- 3-way type system: Veg / Egg / Non-veg

## Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL (optional — services fall back to SQLite)

### Backend Setup

```bash
# Install Python dependencies for each service
cd backend/restaurant && pip install -r requirements.txt
cd ../cart && pip install -r requirements.txt
cd ../order && pip install -r requirements.txt
cd ../profile && pip install -r requirements.txt
cd ../gateway && pip install -r requirements.txt
```

### Frontend Setup

```bash
cd frontend/fooddyyy-react && npm install
cd ../../frontend/restaurant-dashboard && npm install
```

## Running (7 Windows)

| # | Window | Command | Port |
|---|--------|---------|------|
| 1 | Restaurant | `cd backend/restaurant && python main.py` | 8002 |
| 2 | Cart | `cd backend/cart && python main.py` | 8003 |
| 3 | Order | `cd backend/order && python main_fixed.py` | 8004 |
| 4 | Profile | `cd backend/profile && python main.py` | 8005 |
| 5 | Gateway | `cd backend/gateway && python gateway-fixed.py` | 8001 |
| 6 | Customer App | `cd frontend/fooddyyy-react && npm run dev` | 5173 |
| 7 | Dashboard | `cd frontend/restaurant-dashboard && npm run dev` | 5174 |

Or use `RUN_ALL.bat` to start everything automatically.

**Dashboard**: http://localhost:5174/
**Customer App**: http://localhost:5173/

## API Routes

### Restaurant Service (8002)
- `GET /restaurants` — list restaurants
- `GET/POST /restaurants/{id}/update` — get/update restaurant
- `GET /menu/{restaurant_id}` — get menu items
- `POST /menu` — create item
- `POST /menu/{id}` — update item
- `POST /menu/{id}/delete` — delete item
- `POST /menu/upload-csv/{id}` — bulk upload from CSV
- `GET/POST /menu/{id}/add-ons` — get/set item add-ons
- `GET /categories/{restaurant_id}` — list categories
- `POST /categories` — create category
- `POST /categories/{id}` — update category
- `POST /categories/{id}/toggle` — toggle availability (cascades to items)
- `POST /categories/{id}/delete` — delete category
- `GET/POST /add-ons/{restaurant_id}` — list/create add-ons
- `POST /add-ons/{id}/{update,delete}` — update/delete add-on
- `GET/POST /combos/{restaurant_id}` — list/create combos
- `POST /combos/{id}/{update,delete}` — update/delete combo

### Cart Service (8003)
- `POST /cart/add` — add item (or increment qty)
- `GET /cart?user_id=` — get cart
- `POST /cart/update` — update quantity
- `POST /cart/delete` — remove item
- `POST /cart/clear` — clear cart

### Order Service (8004)
- `POST /orders/create` — create order from cart
- `GET /orders?user_id=&restaurant_name=` — list orders
- `GET /orders/{id}` — get order details
- `POST /orders/{id}/advance` — advance status
- `POST /orders/{id}/cancel` — cancel order

### Profile Service (8005)
- `GET /profile/{user_id}` — get profile
- `POST /profile/update` — create/update profile
- `POST /profile/delete` — delete profile

### Gateway (8001)
All above routes are proxied through the gateway. Additional:
- `GET /promo/{code}` — validate promo codes
- `POST /upload` — file upload

## Promo Codes (hardcoded)
`WELCOME10` (10%), `SAVE20` (20%), `HUNGRY15` (15%), `FOODDYYY` (25%), `FLAT50` (50%), `NEWUSER` (30%)

## Database

PostgreSQL at `localhost:5432` with database `fooddyyy`. Each service auto-creates its tables on startup (SQLite fallback if Postgres unavailable).
