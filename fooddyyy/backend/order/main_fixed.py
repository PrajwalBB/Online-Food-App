from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
import uvicorn
import json
import httpx
from database import get_db, engine
from models import Base, Order
from schema import CreateOrderRequest

app = FastAPI(title="Order Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

PROMO_CODES = {"SAVE10": 10, "SAVE20": 20, "HALFOFF": 50}
STATUS_FLOW = ["pending", "accepted", "preparing", "out_for_delivery", "delivered"]

@app.post("/orders/create")
async def create_order(request: CreateOrderRequest, db: Session = Depends(get_db)):
    print(f"\n=== ORDER CREATE DEBUG ===")
    print(f"restaurant_note: '{request.restaurant_note}'")
    print(f"delivery_address: '{request.delivery_address}'")
    print(f"delivery_instructions: '{request.delivery_instructions}'")
    print(f"contact_phone: '{request.contact_phone}'")
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get("http://127.0.0.1:8003/cart", params={"user_id": request.user_id})
            resp.raise_for_status()
            cart = resp.json().get("cart", [])
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Cart service is unavailable") from exc

    if not cart:
        raise HTTPException(status_code=400, detail="Cart is empty")

    if request.restaurant_name:
        cart = [item for item in cart if item.get("restaurant_name") == request.restaurant_name]
    if not cart:
        raise HTTPException(status_code=400, detail="No items found for selected restaurant")

    subtotal = sum(item["price"] * item["quantity"] for item in cart)
    discount = PROMO_CODES.get((request.promo_code or "").upper(), 0)
    total_price = round(subtotal * (1 - discount / 100), 2)

    order = Order(
        user_id=request.user_id,
        items=json.dumps(cart),
        status="pending",
        total_price=total_price,
        restaurant_note=request.restaurant_note,
        delivery_address=request.delivery_address,
        delivery_instructions=request.delivery_instructions,
        contact_phone=request.contact_phone
    )
    
    print(f"Order object before save:")
    print(f"  restaurant_note: '{order.restaurant_note}'")
    print(f"  delivery_address: '{order.delivery_address}'")
    print(f"  delivery_instructions: '{order.delivery_instructions}'")
    print(f"  contact_phone: '{order.contact_phone}'")
    
    try:
        db.add(order)
        db.commit()
        db.refresh(order)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail="Order database is busy. Please try again.") from exc

    print(f"Order object after save:")
    print(f"  ID: {order.id}")
    print(f"  restaurant_note: '{order.restaurant_note}'")
    print(f"  delivery_address: '{order.delivery_address}'")
    print(f"  delivery_instructions: '{order.delivery_instructions}'")
    print(f"  contact_phone: '{order.contact_phone}'")
    print(f"=== END DEBUG ===\n")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post("http://127.0.0.1:8003/cart/clear", json={"user_id": request.user_id, "restaurant_name": request.restaurant_name})
    except httpx.HTTPError:
        pass

    return {
        "id": order.id,
        "status": order.status,
        "total_price": order.total_price,
        "items": order.items,
        "created_at": str(order.created_at),
        "restaurant_note": order.restaurant_note,
        "delivery_address": order.delivery_address,
        "delivery_instructions": order.delivery_instructions,
        "contact_phone": order.contact_phone
    }

@app.post("/orders/{order_id}/advance")
async def advance_status(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cannot advance a cancelled order")
    idx = STATUS_FLOW.index(order.status) if order.status in STATUS_FLOW else 0
    if idx >= len(STATUS_FLOW) - 1:
        raise HTTPException(status_code=400, detail="Order already delivered")
    order.status = STATUS_FLOW[idx + 1]
    try:
        db.commit()
        db.refresh(order)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail="Order database is busy. Please try again.") from exc
    return {"id": order.id, "status": order.status}

@app.post("/orders/{order_id}/cancel")
async def cancel_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status == "delivered":
        raise HTTPException(status_code=400, detail="Cannot cancel a delivered order")
    order.status = "cancelled"
    db.commit()
    db.refresh(order)
    return {"id": order.id, "status": order.status}

@app.get("/orders/{order_id}")
async def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"id": order.id, "items": order.items, "status": order.status, "total_price": order.total_price, "created_at": str(order.created_at), "delivery_address": order.delivery_address, "delivery_instructions": order.delivery_instructions, "contact_phone": order.contact_phone, "restaurant_note": order.restaurant_note}

@app.get("/orders")
async def get_orders(user_id: str | None = None, restaurant_name: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Order)
    if user_id:
        query = query.filter(Order.user_id == user_id)
    orders = query.order_by(Order.id.desc()).all()
    result = []
    for o in orders:
        items = []
        try:
            items = json.loads(o.items or "[]")
        except json.JSONDecodeError:
            items = []
        if restaurant_name and not any(item.get("restaurant_name") == restaurant_name for item in items):
            continue
        result.append({"id": o.id, "user_id": o.user_id, "items": o.items, "status": o.status, "total_price": o.total_price, "created_at": str(o.created_at), "delivery_address": o.delivery_address, "delivery_instructions": o.delivery_instructions, "contact_phone": o.contact_phone, "restaurant_note": o.restaurant_note})
    return result

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
