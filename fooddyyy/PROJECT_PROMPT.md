# Fooddyyy — Full Project Prompt

## Project Overview

**Fooddyyy** is a full-stack food delivery web application built as a microservices architecture. It has a React frontend (Vite + Tailwind CSS) and a Python FastAPI backend split into 5 independent services communicating through an API gateway.

---

## Tech Stack

### Frontend
- React 19 + Vite 8
- Tailwind CSS v4
- Leaflet.js (map/location picker)
- vite-plugin-pwa (PWA support)
- No component library — all UI is custom

### Backend
- Python FastAPI (each service is independent)
- SQLAlchemy ORM
- PostgreSQL (primary DB via `.env`) with SQLite fallback
- httpx (inter-service HTTP calls)
- uvicorn (ASGI server)

---

## Folder Structure

```
fooddyyy/
├── backend/
│   ├── gateway/
│   │   ├── gateway-fixed.py     ← ACTIVE gateway (used by bat files)
│   │   ├── main.py              ← alternate gateway (not used)
│   │   └── requirements.txt
│   ├── restaurant/
│   │   ├── main.py              ← Restaurant + Menu service (port 8002)
│   │   └── requirements.txt
│   ├── cart/
│   │   ├── main.py              ← Cart service (port 8003)
│   │   └── requirements.txt
│   ├── order/
│   │   ├── main_fixed.py        ← ACTIVE order service (port 8004)
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schema.py
│   │   └── requirements.txt
│   └── profile/
│       ├── main.py              ← Profile service (port 8005)
│       └── requirements.txt
├── frontend/
│   ├── fooddyyy-react/          ← Customer-facing app (port 5173)
│   │   ├── src/
│   │   │   ├── App.jsx          ← Entire frontend (single file)
│   │   │   ├── api.js           ← apiGet / apiPost helpers
│   │   │   ├── App.css
│   │   │   ├── index.css
│   │   │   └── main.jsx
│   │   ├── public/              ← icons, favicon, manifest
│   │   ├── index.html
│   │   ├── vite.config.js
│   │   ├── package.json
│   │   └── .gitignore
│   └── restaurant-dashboard/    ← Restaurant dashboard (port 5174)
│       ├── src/
│       │   ├── RestaurantDashboard.jsx  ← Single-file dashboard
│       │   ├── api.js
│       │   └── main.jsx
│       ├── index.html
│       ├── vite.config.js
│       └── package.json
├── .env
├── RUN_ALL.bat                  ← Starts all services + frontend
├── RESTART.bat                  ← Kills and restarts all services
├── start_services.bat
├── README.md
├── PROJECT_PROMPT.md
├── TODO.md
└── DOCUMENTATION.md
```

---

## Service Ports

| Service            | Port | Entry File                              |
|--------------------|------|-----------------------------------------|
| Gateway            | 8000 | `backend/gateway/gateway-fixed.py`      |
| Restaurant         | 8002 | `backend/restaurant/main.py`            |
| Cart               | 8003 | `backend/cart/main.py`                  |
| Order              | 8004 | `backend/order/main_fixed.py`           |
| Profile            | 8005 | `backend/profile/main.py`               |
| Customer Frontend  | 5173 | `frontend/fooddyyy-react/` Vite dev     |
| Dashboard Frontend | 5174 | `frontend/restaurant-dashboard/` Vite   |

---

## Environment Variables (`.env`)

```
DATABASE_URL=postgresql://postgres@localhost:5432/fooddyyy
GATEWAY_URL=http://localhost:8000
RESTAURANT_SERVICE_URL=http://localhost:8002
CART_SERVICE_URL=http://localhost:8003
ORDER_SERVICE_URL=http://localhost:8004
PROFILE_SERVICE_URL=http://localhost:8005
REDIS_URL=redis://localhost:6379/0
CACHE_TTL=300
```

---

## How to Run

Use `RUN_ALL.bat` — it:
1. Starts PostgreSQL
2. Starts Restaurant service (port 8002)
3. Starts Cart service (port 8003)
4. Starts Order service (port 8004) using `main_fixed.py`
5. Starts Profile service (port 8005)
6. Starts Gateway (port 8001) using `gateway-fixed.py`
7. Starts Customer frontend (port 5173)
8. Starts Dashboard frontend (port 5174)

Or run 7 individual windows (see README.md).

Open Customer App: `http://localhost:5173/`
Open Dashboard: `http://localhost:5174/`

> **Note:** After our session, the gateway now runs on port **8000** (changed from 8001 due to a stuck port). All frontend Vite configs proxy to `localhost:8000`. The `.env` file has `GATEWAY_URL=http://localhost:8000`.

---

## API Gateway (`gateway-fixed.py`) — Port 8000

The active gateway proxies all frontend requests to the appropriate microservice.

### Routes — Restaurant (proxied to :8002)
| Method | Path |
|--------|------|
| GET | `/restaurants` |
| GET/POST | `/restaurants/{id}/update` |
| GET | `/menu/{restaurant_id}` |
| POST | `/menu` |
| POST | `/menu/{item_id}` |
| POST | `/menu/{item_id}/delete` |
| POST | `/menu/upload-csv/{restaurant_id}` |
| GET/POST | `/menu/{item_id}/add-ons` |
| GET | `/categories/{restaurant_id}` |
| POST | `/categories` |
| POST | `/categories/{category_id}` |
| POST | `/categories/{category_id}/toggle` |
| POST | `/categories/{category_id}/delete` |
| GET | `/add-ons/{restaurant_id}` |
| POST | `/add-ons` |
| POST | `/add-ons/{add_on_id}` |
| POST | `/add-ons/{add_on_id}/delete` |
| GET/POST | `/combos/{restaurant_id}` |
| POST | `/combos/{combo_id}/{update,delete}` |
| GET | `/promos/{restaurant_id}` |
| POST | `/promos` |
| POST | `/promos/{promo_id}` |
| POST | `/promos/{promo_id}/toggle` |
| POST | `/promos/{promo_id}/delete` |
| GET | `/spend-save/{restaurant_id}` |
| POST | `/spend-save` |
| POST | `/spend-save/{rule_id}` |
| POST | `/spend-save/{rule_id}/toggle` |
| POST | `/spend-save/{rule_id}/delete` |
| GET | `/bulk-discounts/{restaurant_id}` |
| POST | `/bulk-discounts` |
| POST | `/bulk-discounts/{discount_id}` |
| POST | `/bulk-discounts/{discount_id}/toggle` |
| POST | `/bulk-discounts/{discount_id}/delete` |

### Routes — Cart (proxied to :8003)
| Method | Path |
|--------|------|
| POST | `/cart/add` |
| GET | `/cart?user_id=` |
| POST | `/cart/update` |
| POST | `/cart/delete` |
| POST | `/cart/clear` |

### Routes — Order (proxied to :8004)
| Method | Path |
|--------|------|
| POST | `/orders/create` |
| GET | `/orders?user_id=` |
| GET | `/orders/{id}` |
| POST | `/orders/{id}/advance` |
| POST | `/orders/{id}/cancel` |

### Routes — Profile (proxied to :8005)
| Method | Path |
|--------|------|
| GET | `/profile/{user_id}` |
| POST | `/profile/update` |
| POST | `/profile/delete` |

### Local Gateway Routes
| Method | Path | Description |
|--------|------|-------------|
| GET | `/promo/{code}` | Validate promo code |
| POST | `/upload` | File upload |
| GET | `/geocode/{path}` | Proxy to Nominatim OSM |

### Promo Codes
- `WELCOME10` → 10% off
- `SAVE20` → 20% off
- `HUNGRY15` → 15% off
- `FOODDYYY` → 25% off
- `FLAT50` → 50% off
- `NEWUSER` → 30% off

---

## Restaurant Service (`backend/restaurant/main.py`) — Port 8002

### Database Models

**`restaurants`** table:
`id`, `name`, `description`, `image` (URL), `delivery_time`, `latitude`, `longitude`, `restaurant_type` (veg/nonveg), `address`, `is_open` (bool), `open_time`, `close_time`, `available_days` (comma-separated)

**`menu_items`** table:
`id`, `restaurant_id`, `name`, `price`, `image` (URL), `is_veg` (bool), `is_egg` (bool), `is_available` (bool), `category`, `description` (text), `snooze_until` (datetime), `start_time` (string), `end_time` (string)

**`categories`** table:
`id`, `restaurant_id`, `name`, `start_time` (string), `end_time` (string), `is_available` (bool), `snooze_until` (datetime), `saved_item_states` (JSON string)

**`add_ons`** table:
`id`, `restaurant_id`, `name`, `price`, `is_veg` (bool), `is_egg` (bool), `is_available` (bool), `category` (string)

**`combos`** table:
`id`, `restaurant_id`, `name`, `price`, `original_price`, `image`, `is_available` (bool)

**`combo_items`** table:
`id`, `combo_id`, `item_id`, `quantity`

**`item_add_ons`** (association table):
`id`, `item_id`, `add_on_id`

**`upsell_rules`** table (Spend & Save — DB name kept for compatibility):
`id`, `restaurant_id`, `name`, `rule_type` (cart/checkout), `min_cart_value`, `target_cart_value`, `reward_type` (discount_percent/free_item/free_delivery), `reward_value`, `discount_scope` (all/category/items), `discount_scope_value`, `reward_item_name`, `message`, `is_active`, `valid_from`, `valid_until`, `time_from`, `time_until`, `created_at`

**`bulk_discounts`** table:
`id`, `restaurant_id`, `name`, `scope` (all/category/categories/items), `scope_value`, `discount_type` (percent/flat), `discount_value`, `is_active`, `valid_from`, `valid_until`, `time_from`, `time_until`, `created_at`

### Type System
- **Veg**: `is_veg=true, is_egg=false`
- **Egg**: `is_veg=false, is_egg=true`
- **Non-veg**: `is_veg=false, is_egg=false`
- No default — user must actively select

### Seeded Data (7 restaurants, 44 menu items)
All demo restaurants near **Jnanabharathi ward, Bengaluru** (~12.954, 77.514).

| ID | Name | Type | Delivery | Coordinates |
|----|------|------|----------|-------------|
| 1 | Restaurant 1 | nonveg | 30-45 min | 12.9540, 77.5140 |
| 2 | Restaurant 2 | nonveg | 25-40 min | 12.9558, 77.5162 |
| 3 | Restaurant 3 | veg | 35-50 min | 12.9521, 77.5118 |
| 4 | Restaurant 4 | veg | 20-35 min | 12.9575, 77.5195 |
| 5 | Restaurant 5 | veg | 30-45 min | 12.9505, 77.5080 |
| 6 | Restaurant 6 | veg | 25-35 min | 12.9562, 77.5230 |
| 7 | Restaurant 7 | veg | 15-25 min | 12.9530, 77.5155 |

Pure Veg restaurants (IDs 4, 5, 7) shown with 🌱 badge on card.

### Key Behaviors
- **Snooze**: Items and categories have `snooze_until` (datetime). Dashboard sets via 30min/1hr/2hr/4hr presets or manual datetime. `reactivate_snoozed()` runs on GET menu and category toggle — if `snooze_until` is past, clears it.
- **Category cascade toggle**: When category toggled OFF, saves each item's `is_available` to `saved_item_states` JSON, then sets all items unavailable. When toggled ON, restores items from saved states.
- **Timing cascade**: Items have `start_time`/`end_time`. Frontend shows "Category Default" vs "Custom" toggle. If custom not set, falls back to category times, then restaurant times. Custom item times shown as amber badge.
- **Available days**: Stored as comma-separated day names. All 7 selected → displays "All Days". Customer blocks ordering if today not in available_days.
- **Overnight ranges**: `isCategoryAvailable()` handles times like 11:00 PM – 2:00 AM.
- **Coordinates force-updated** on every backend startup.
- **Auto-migration** via `seed()`: new columns added via ALTER TABLE if missing.

---

## Cart Service (`backend/cart/main.py`) — Port 8003

### Database Model
**`cart`** table: `id`, `user_id`, `item_id`, `quantity`, `price`, `name`, `restaurant_name`, `add_ons` (Text — JSON array of add-on IDs)

### Endpoints
- `POST /cart/add` — adds item or increments quantity if exists
- `GET /cart?user_id=` — get all cart items for user
- `POST /cart/update` — update quantity (deletes if qty <= 0)
- `POST /cart/delete` — remove specific item
- `POST /cart/clear` — clear all or by restaurant_name

---

## Order Service (`backend/order/main_fixed.py`) — Port 8004

### Database Model (`models.py`)
**`orders`** table: `id`, `user_id`, `items` (JSON string), `status`, `total_price`, `created_at`, `restaurant_note`, `delivery_address`, `delivery_instructions`, `contact_phone`

### Order Status Flow
`pending` → `accepted` → `preparing` → `out_for_delivery` → `delivered`

Orders can also be set to `cancelled` via `POST /orders/{id}/cancel`. Advancing on `cancelled` or `delivered` is rejected.

### Endpoints
- `POST /orders/create` — fetches cart from :8003, calculates total with promo, saves order, clears cart
- `GET /orders?user_id=&restaurant_name=` — list orders (newest first)
- `GET /orders/{id}` — get single order
- `POST /orders/{id}/advance` — advance status
- `POST /orders/{id}/cancel` — cancel order

---

## Profile Service (`backend/profile/main.py`) — Port 8005

### Database Model
**`profiles`** table: `id`, `user_id` (unique), `name`, `mobile`, `email`, `dob`, `gender`, `addresses` (JSON text), `favorites` (JSON text), `payments` (JSON text), `preferences` (JSON text)

### Validation
- `mobile`: must be exactly 10 digits
- `gender`: must be `male`, `female`, or `other`

### Endpoints
- `GET /profile/{user_id}` — returns profile or empty defaults
- `POST /profile/update` — upsert profile, supports `new_user_id` to rename user
- `POST /profile/delete` — delete profile

---

## Frontend (`frontend/fooddyyy-react/src/App.jsx`) — Single File React App

The entire frontend is one large `App.jsx` file (2939 lines).

### Views / Pages (controlled by `view` state, no router)
- `restaurants` — home page, restaurant grid with search, filters, sort
- `menu` — restaurant menu with category filter, add-to-cart, combos
- `cart` — cart items grouped by restaurant, checkout button
- `checkout` — 2-step checkout (delivery details → order summary)
- `locationPicker` — address selection (map, saved, GPS, self-pickup)
- `orderSuccess` — order confirmation + live status tracking
- `profile` — user profile, addresses, payment methods, order history

### Key State Variables
```
userId, view, restaurants, globalMenu, menu, cart, orders, lastOrderId,
selectedRestaurant, checkoutRest, vegMode, vegSubFilter, activeCategory,
darkMode, search, promoCode/promoDiscount/promoMsg,
selectedAddress, deliveryInstructions, contactPhone, receiverName,
profile, userLocation, currentLocationLabel,
showAddonPopup, addonPopupItem, itemAddons, selectedAddons
```

### Internal Components (defined inside App.jsx)
- `QtyInput` — controlled number input with blur validation
- `FoodTypeSymbol` — veg/egg/non-veg colored indicator
- `FoodVisual` — image with skeleton loader + initials fallback
- `SwipeToDelete` — touch swipe-left-to-delete wrapper (80px threshold)

### API Configuration (`api.js`)
```js
apiGet(path)    // uses cache: 'no-store' + _t=Date.now() to prevent caching
apiPost(path, body)
```

Vite proxies all API calls to `http://localhost:8001` (gateway).

---

## Customer App Features

### Location
- GPS via `navigator.geolocation` → reverse geocoded to address label
- Fallback chain if denied: ipapi.co → ip-api.com → default Jnanabharathi coords
- Haversine distance displayed on restaurant cards (informational only)
- Leaflet map address picker in checkout

### Menu Page
- Category filter tabs loaded from globalMenu
- Category-only popup — tapping opens a popup showing just category names with item counts; selecting a category scrolls to that section via `scrollIntoView` + `scroll-mt-[130px]` CSS
- Sort by: Price Low-High / High-Low
- Price filter: All / Under ₹100 / ₹150 / ₹200
- Veg filter toggle
- **Add-on flow**: pressing "Add to Cart" fetches `GET /menu/{item_id}/add-ons` — if add-ons exist, shows popup with grouped checkboxes; "Done" sends selected IDs, "Skip" sends empty array
- Add-on price is added to item price when posting to cart
- Floating "View Cart" bar at bottom

### Cart
- Items grouped by restaurant (collapsible)
- Quantity controls (− / +) + delete button
- Swipe left to delete on mobile
- Add-on count badge shown per item (`+X add-on(s)`)
- Per-restaurant subtotal
- "Add more items" → back to that restaurant's menu
- **Back button**: navigates to single restaurant's menu page (uses `goBackRef` pattern + popstate listener)

### Checkout (2 Steps)
**Step 1 — Delivery Details:**
- Delivery address picker: Pick on Map, Saved addresses, Self-pickup
- **Receiver name** + **contact phone** — validated (non-empty name, 10+ digit phone)
- Delivery time: ASAP or Schedule for later
- Delivery instructions dropdown

**Step 2 — Order Summary:**
- Items breakdown with add-on indication
- "Craving more?" — add items from same restaurant
- Note to restaurant + No cutlery checkbox
- Promo code input + "View Available Offers" accordion
- Subtotal / Discount / Delivery fee / Total
- Place Order button

### Order Tracking
- Animated confirmation with order ID
- Live status progress bar (pending → accepted → preparing → out_for_delivery → delivered)
- Auto-polls `GET /orders` every 5s while order is active
- "Advance Status →" demo button
- Floating "Track →" button on restaurants page when active order exists
- Order History: active orders → live tracking, past orders → detail popup

### Profile
- Avatar with first letter of name
- View/Edit: name, mobile, email, DOB, gender
- Saved Addresses (add with Photon geocoding)
- Payment Methods (Card / UPI / Net Banking)
- Order History (collapsible)
- Preferences (Push Notifications, Email Updates)
- Logout with confirmation

### Dark Mode
- Toggle on home page (desktop top-right, mobile bottom nav)
- Persisted in localStorage
- Applied via `document.documentElement.classList.toggle('dark')`

---

## Restaurant Dashboard (`frontend/restaurant-dashboard/src/RestaurantDashboard.jsx`)

Single-file React app for restaurant owners.

### Views (controlled by `tab` state)
- `orders` — incoming orders with sound alerts, status management, bill slip printing
- `reports` — revenue + orders reports with clickable preset periods (Today/Week/Month) + custom date range
- `menu` — sub-tabs: Items, Categories, Add-ons, Combos
- `offers` — sub-tabs: Promo Codes, Spend & Save, Bulk Discounts
- `profile` — restaurant profile editing with map picker

### Orders Tab
- Order cards with status badges (color-coded)
- Accept → Preparing → Out for Delivery → Delivered (advance button)
- Cancel button
- **Print Bill**: `printSlip()` generates HTML + opens in blank window for print
- New order alert sound + modal popup

### Reports Tab
- **Revenue subsection**: preset cards (Today/Week/Month) — clickable toggles `selectedPeriod` and shows filtered order list below
- **Orders subsection**: total/pending/cancelled counts
- Custom date range with From/To inputs
- Reports show all orders (no restaurant_name filter — API already scoped)

### Menu Tab — Items
- "Current Menu" header with **Export CSV** button + **Add Menu** button
- Bulk Upload CSV collapsible section (import)
- Items grouped by category, each showing image, name, type badge, price
- Availability toggle per item
- Edit/Delete buttons
- Item form: name, price, image URL, category, description (textarea, max 20 words + counter), type toggle (Veg/Egg/Non-veg)
- Timing: "Category Default" vs "Custom" toggle — custom `start_time`/`end_time` shown as amber badge
- Add-on section in form — multi-select picker (stays open, closed via "Done")

### Menu Tab — Categories
- Category list with Available/Hidden toggle
- Toggle cascades to items: saves item states to `saved_item_states`, restores on toggle ON
- Snooze options per category: 30min, 1hr, 2hr, 4hr, Manual
- Countdown badge (⏰ Xm) on snoozed items
- Timing: "Restaurant Default" vs "Custom" toggle

### Menu Tab — Add-ons
- CRUD: name, price, type (Veg/Egg/Non-veg), category
- Grouped by category in customer picker popup

### Menu Tab — Combos
- CRUD: auto-generated name from items, combo price, original price, image
- Item selection checkboxes
- Availability toggle

### Profile Tab
- Restaurant name, description, delivery time
- Type: veg/nonveg
- Open/Close time picker (text input + datalist + AM/PM select)
- Available days (multi-select)
- Location picker with Leaflet map

### Offers Tab — Promo Codes
- CRUD for percentage-off promo codes with min order thresholds
- List with active/inactive toggle

### Offers Tab — Spend & Save (formerly "Upsell Rules")
- Cart-value threshold rewards (not item-triggered)
- `rule_type`: `cart` (popup after adding items) or `checkout` (banner at checkout)
- Fields: name, rule_type, min_cart_value, target_cart_value, reward_type (discount_percent/free_item/free_delivery), reward_value, discount_scope (all/category/items), discount_scope_value, reward_item_name, message, dates/times
- List with active/inactive toggle, edit, delete
- Customer app shows progress bar + remaining amount to unlock reward

### Offers Tab — Bulk Discounts
- Apply same discount (percent or flat) to groups of items
- **Scope options:**
  - `All items` — applies to every item
  - `Items in a category` — pick one category, then radio: "All items" or "Specific items" (shows filtered checkboxes)
  - `Items in categories` — multi-select categories, then radio: "All items in selected" or "Specific items" (shows items from all selected categories)
  - `Specific items` — pick any items across all categories
- Fields: name, scope, discount_type (percent/flat), discount_value, dates/times
- List with active/inactive toggle, edit, delete
- Customer app `getItemDiscount()` applies discount per-item based on scope/scope_value

### Key Patterns
- `apiGet` uses `cache: 'no-store'` + timestamp param to prevent browser caching
- Time pickers: text `<input>` with `<datalist>` (15-min intervals) + AM/PM `<select>`
- Tab bar in sticky container between header and main content
- All times stored as 12-hour strings ("09:00 AM", "11:00 PM")
- CSV columns: `isveg`, `isavailable` with `yes`/`no` values
- **Offers state variables:** `promos`/`promoForm`, `spendSaveRules`/`spendSaveForm`, `bulkDiscounts`/`bulkForm` + `bulkCategoryMode`/`bulkCategoryItems` (single-category specific), `bulkCategoriesMode`/`bulkCategoriesItems` (multi-category specific)

---

## Data Flow Example (Place Order)

1. User browses restaurants → `GET /restaurants` → gateway → restaurant service
2. User selects restaurant → `GET /menu/{id}` → menu items loaded
3. User taps "Add to Cart" on item with add-ons → `GET /menu/{item_id}/add-ons` → popup appears → user selects → `POST /cart/add` with `add_ons` array + price including add-on total
4. User checks out → fills name + phone → `POST /orders/create` → order service fetches cart from cart service, applies promo, saves order, clears cart
5. Frontend polls `GET /orders?user_id=` every 5s
6. Dashboard receives order → status advances via `POST /orders/{id}/advance`

---

## Frontend Constants

```js
ITEM_REST_MAP = {1-6: 'Restaurant 1', 7-12: 'Restaurant 2', ...}
PURE_VEG_IDS = [4, 5, 7]
VEG_SERVING_IDS = [1, 2, 3, 4, 5, 6, 7]
DELIVERY_FEE = 30
```

## Local Storage Keys
- `userId` — current user ID (default: `user123`)
- `darkMode` — `'true'` or `'false'`
- `fooddyyy_profile_{userId}` — cached profile JSON

---

## PWA Config
- Auto-update service worker
- App name: Fooddyyy
- Icons: favicon.svg, icon-192.png, icon-512.png
- Caches: js, css, html, svg, png, ico, woff2

---

## Known Behaviors / Notes
- `globalMenu` loads once on app start (guarded — won't reload if already populated)
- `.db` files rebuilt on schema changes — `create_all()` only creates missing tables, not columns
- Both gateway files (`gateway-fixed.py`, `main.py`) bind to port 8001 — only one at a time
- Backend servers need restart after code changes
- Dashboard polls every 5s for orders; snooze check runs on GET menu + category toggle
- `convertTo24hr()` helper exists but unused by time pickers
- Snooze countdown badges show remaining minutes
- Category/item time cascade: item → category → restaurant
- `goBackRef` pattern: ref always pointing to latest `goBack` to avoid stale closure in popstate listener
- Checkout validation at two points: "Save & Continue" and `placeOrder()`
- Customer cart `add_ons` column stores JSON array of add-on IDs; migration auto-runs on cart service restart
