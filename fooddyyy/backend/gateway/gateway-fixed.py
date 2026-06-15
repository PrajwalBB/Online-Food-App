from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
import httpx, uvicorn, os, uuid, re
from pydantic import BaseModel
from dotenv import load_dotenv
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../../.env'))

RESTAURANT_URL = os.getenv("RESTAURANT_SERVICE_URL", "http://localhost:8002")
CART_URL = os.getenv("CART_SERVICE_URL", "http://localhost:8003")
ORDER_URL = os.getenv("ORDER_SERVICE_URL", "http://localhost:8004")
PROFILE_URL = os.getenv("PROFILE_SERVICE_URL", "http://localhost:8005")
GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8001")
GATEWAY_PORT = int(re.search(r':(\d+)$', GATEWAY_URL).group(1))

limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    try:
        with open("complete-professional-ui.html", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"<h1>Error: {str(e)}</h1>"

class CartItem(BaseModel):
    item_id: int
    quantity: int
    price: float
    name: str | None = None
    restaurant_name: str | None = None
    add_ons: list[int] = []
    restaurant_note: str | None = ""
    delivery_address: str | None = ""
    delivery_instructions: str | None = ""
    contact_phone: str | None = ""

class CartAdd(BaseModel):
    user_id: str
    item: CartItem

class CartUpdate(BaseModel):
    user_id: str
    item_id: int
    quantity: int

class CartDelete(BaseModel):
    user_id: str
    item_id: int

class OrderCreate(BaseModel):
    user_id: str
    promo_code: str | None = None
    restaurant_name: str | None = None
    restaurant_note: str | None = ""
    delivery_address: str | None = ""
    delivery_instructions: str | None = ""
    contact_phone: str | None = ""

class MenuItemPayload(BaseModel):
    restaurant_id: int
    name: str
    price: float
    image: str | None = ""
    is_veg: bool = False
    is_available: bool = True
    category: str | None = None



UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1] or ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(UPLOAD_DIR, filename)
    with open(path, "wb") as f:
        f.write(await file.read())
    return {"url": f"/uploads/{filename}"}

@app.get("/promo/{code}")
async def validate_promo(code: str):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/promo/{code}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"valid": False, "error": str(e)}

@app.get("/promos/{restaurant_id}")
async def list_promos(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/promos/{restaurant_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"promos": []}

@app.post("/promos")
async def create_promo(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/promos', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Promo: {str(e)}"}

@app.post("/promos/{promo_id}")
async def update_promo(promo_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/promos/{promo_id}', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Promo: {str(e)}"}

@app.post("/promos/{promo_id}/toggle")
async def toggle_promo(promo_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/promos/{promo_id}/toggle', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Promo: {str(e)}"}

@app.post("/promos/{promo_id}/delete")
async def delete_promo(promo_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/promos/{promo_id}/delete')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Promo: {str(e)}"}

@app.get("/spend-save/{restaurant_id}")
async def list_spend_saves(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/spend-save/{restaurant_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"spend_saves": []}

@app.post("/spend-save")
async def create_spend_save(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/spend-save', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"SpendSave: {str(e)}"}

@app.post("/spend-save/{rule_id}")
async def update_spend_save(rule_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/spend-save/{rule_id}', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"SpendSave: {str(e)}"}

@app.post("/spend-save/{rule_id}/toggle")
async def toggle_spend_save(rule_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/spend-save/{rule_id}/toggle', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"SpendSave: {str(e)}"}

@app.post("/spend-save/{rule_id}/delete")
async def delete_spend_save(rule_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/spend-save/{rule_id}/delete')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"SpendSave: {str(e)}"}

@app.get("/bulk-discounts/{restaurant_id}")
async def list_bulk_discounts(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/bulk-discounts/{restaurant_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"bulk_discounts": []}

@app.post("/bulk-discounts")
async def create_bulk_discount(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/bulk-discounts', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"BulkDiscount: {str(e)}"}

@app.post("/bulk-discounts/{discount_id}")
async def update_bulk_discount(discount_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/bulk-discounts/{discount_id}', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"BulkDiscount: {str(e)}"}

@app.post("/bulk-discounts/{discount_id}/toggle")
async def toggle_bulk_discount(discount_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/bulk-discounts/{discount_id}/toggle', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"BulkDiscount: {str(e)}"}

@app.post("/bulk-discounts/{discount_id}/delete")
async def delete_bulk_discount(discount_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/bulk-discounts/{discount_id}/delete')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"BulkDiscount: {str(e)}"}

@app.get("/restaurants")
async def restaurants():
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/restaurants')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Restaurant (8002): {str(e)}"}

@app.get("/restaurants/{restaurant_id}")
async def restaurant_detail(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/restaurants/{restaurant_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Restaurant (8002): {str(e)}"}

@app.post("/restaurants/{restaurant_id}/update")
async def restaurant_update(restaurant_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/restaurants/{restaurant_id}/update', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Restaurant (8002): {str(e)}"}

@app.get("/orders/{order_id}")
async def order_receipt(order_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{ORDER_URL}/orders/{order_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Order (8004): {str(e)}"}

@app.get("/menu/{restaurant_id}")
async def menu(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/menu/{restaurant_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Menu: {str(e)}"}

@app.post("/menu")
async def menu_create(item: MenuItemPayload):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/menu', json=item.dict())
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Menu: {str(e)}"}, status_code=500)

@app.post("/menu/{item_id}")
async def menu_update(item_id: int, item: MenuItemPayload):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/menu/{item_id}', json=item.dict())
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Menu: {str(e)}"}, status_code=500)

@app.post("/menu/{item_id}/delete")
@limiter.limit("30/minute")
async def menu_delete(request: Request, item_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/menu/{item_id}/delete')
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Restaurant (8002): {str(e)}"}, status_code=500)

@app.post("/menu/upload-csv/{restaurant_id}")
async def menu_upload_csv(restaurant_id: int, request: Request):
    try:
        body = await request.body()
        ct = request.headers.get("content-type", "")
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/menu/upload-csv/{restaurant_id}', content=body, headers={"content-type": ct})
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Menu: {str(e)}"}, status_code=500)

@app.get("/categories/{restaurant_id}")
async def categories_list(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/categories/{restaurant_id}')
        return r.json()
    except Exception as e:
        return {"error": f"Categories: {str(e)}"}

@app.post("/categories")
async def categories_create(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/categories', json=body)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Categories: {str(e)}"}, status_code=500)

@app.post("/categories/{category_id}")
async def categories_update(category_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/categories/{category_id}', json=body)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Categories: {str(e)}"}, status_code=500)

@app.post("/categories/{category_id}/toggle")
async def categories_toggle(category_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/categories/{category_id}/toggle')
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Categories: {str(e)}"}, status_code=500)

@app.post("/categories/{category_id}/delete")
async def categories_delete(category_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/categories/{category_id}/delete')
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Categories: {str(e)}"}, status_code=500)

@app.get("/add-ons/{restaurant_id}")
async def add_ons_list(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/add-ons/{restaurant_id}')
        return r.json()
    except Exception as e:
        return {"error": f"Add-ons: {str(e)}"}

@app.post("/add-ons")
async def add_ons_create(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/add-ons', json=body)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Add-ons: {str(e)}"}, status_code=500)

@app.post("/add-ons/{add_on_id}")
async def add_ons_update(add_on_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/add-ons/{add_on_id}', json=body)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Add-ons: {str(e)}"}, status_code=500)

@app.post("/add-ons/{add_on_id}/delete")
async def add_ons_delete(add_on_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/add-ons/{add_on_id}/delete')
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Categories: {str(e)}"}, status_code=500)

@app.get("/combos/{restaurant_id}")
async def combos_list(restaurant_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/combos/{restaurant_id}')
        return r.json()
    except Exception as e:
        return {"error": f"Combos: {str(e)}"}

@app.post("/combos")
async def combos_create(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/combos', json=body)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Combos: {str(e)}"}, status_code=500)

@app.post("/combos/{combo_id}")
async def combos_update(combo_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/combos/{combo_id}', json=body)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Combos: {str(e)}"}, status_code=500)

@app.post("/combos/{combo_id}/delete")
async def combos_delete(combo_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/combos/{combo_id}/delete')
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Combos: {str(e)}"}, status_code=500)

@app.get("/menu/{item_id}/add-ons")
async def item_add_ons_list(item_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{RESTAURANT_URL}/menu/{item_id}/add-ons')
        return r.json()
    except Exception as e:
        return {"error": f"Add-ons: {str(e)}"}

@app.post("/menu/{item_id}/add-ons")
async def item_add_ons_update(item_id: int, request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{RESTAURANT_URL}/menu/{item_id}/add-ons', json=body)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Add-ons: {str(e)}"}, status_code=500)

@app.post("/cart/add")
@limiter.limit("30/minute")
async def cart_add(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{CART_URL}/cart/add', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Cart (8003): {str(e)}"}

@app.get("/cart")
async def cart(user_id: str):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{CART_URL}/cart?user_id={user_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Cart (8003): {str(e)}"}

@app.post("/cart/update")
async def cart_update(req: CartUpdate):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{CART_URL}/cart/update', json=req.dict())
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Cart (8003): {str(e)}"}

@app.post("/cart/delete")
async def cart_delete(req: CartDelete):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{CART_URL}/cart/delete', json=req.dict())
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Cart (8003): {str(e)}"}

@app.post("/cart/clear")
async def cart_clear(req: CartDelete):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{CART_URL}/cart/clear', json=req.dict())
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Cart (8003): {str(e)}"}

@app.post("/orders/create")
@limiter.limit("10/minute")
async def orders_create(request: Request, item: OrderCreate):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{ORDER_URL}/orders/create', json=item.dict())
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Order (8004): {str(e)}"},  status_code=500)

@app.get("/orders")
async def orders(user_id: str | None = None, restaurant_name: str | None = None):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            params = {}
            if user_id:
                params["user_id"] = user_id
            if restaurant_name:
                params["restaurant_name"] = restaurant_name
            r = await client.get(f'{ORDER_URL}/orders', params=params)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Order (8004): {str(e)}"}

@app.post("/orders/{order_id}/advance")
@limiter.limit("20/minute")
async def order_advance(request: Request, order_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{ORDER_URL}/orders/{order_id}/advance')
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))
    except Exception as e:
        return JSONResponse({"error": f"Order (8004): {str(e)}"},  status_code=500)

@app.post("/orders/{order_id}/cancel")
@limiter.limit("20/minute")
async def order_cancel(request: Request, order_id: int):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{ORDER_URL}/orders/{order_id}/cancel')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Order (8004): {str(e)}"}

@app.get("/profile/{user_id}")
async def profile_get(user_id: str):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f'{PROFILE_URL}/profile/{user_id}')
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Profile (8005): {str(e)}"}

@app.post("/profile/update")
async def profile_update(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{PROFILE_URL}/profile/update', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Profile (8005): {str(e)}"}

@app.post("/profile/delete")
async def profile_delete(request: Request):
    try:
        body = await request.json()
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f'{PROFILE_URL}/profile/delete', json=body)
            r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Profile (8005): {str(e)}"}

@app.get("/geocode/{path:path}")
async def geocode_proxy(path: str, lat: str = None, lon: str = None, q: str = None, format: str = "json", limit: int = 5, addressdetails: int = 1):
    try:
        params = {"format": format, "addressdetails": addressdetails}
        if path == "reverse" and lat and lon:
            params.update({"lat": lat, "lon": lon})
        elif path == "search" and q:
            params.update({"q": q, "limit": limit})
        else:
            return {"error": "Invalid geocode request"}
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(f"https://nominatim.openstreetmap.org/{path}", params=params, headers={"User-Agent": "Fooddyyy/1.0"})
        return Response(content=r.content, media_type="application/json")
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=GATEWAY_PORT)
