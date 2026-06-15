from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
from sqlalchemy import create_engine, Column, Integer, String, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from dotenv import load_dotenv
import os, uvicorn

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../../.env'))
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres@localhost:5432/fooddyyy")

app = FastAPI(title="Cart Service")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

if DATABASE_URL.startswith("postgresql"):
    engine = create_engine(DATABASE_URL, pool_size=10, max_overflow=20, pool_pre_ping=True)
else:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class CartRow(Base):
    __tablename__ = "cart"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    item_id = Column(Integer)
    quantity = Column(Integer)
    price = Column(Float)
    name = Column(String, nullable=True)
    restaurant_name = Column(String, nullable=True)
    add_ons = Column(Text, nullable=True, default="[]")

Base.metadata.create_all(bind=engine)
try:
    from sqlalchemy import inspect, text as _text
    inspector = inspect(engine)
    if 'add_ons' not in [c['name'] for c in inspector.get_columns('cart')]:
        with engine.connect() as conn:
            conn.execute(_text("ALTER TABLE cart ADD COLUMN add_ons TEXT DEFAULT '[]'"))
            conn.commit()
except:
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class CartItem(BaseModel):
    item_id: int
    quantity: int
    price: float
    name: str | None = None
    restaurant_name: str | None = None
    add_ons: list[int] = []

class AddToCartRequest(BaseModel):
    user_id: str
    item: CartItem

class UpdateCartRequest(BaseModel):
    user_id: str
    item_id: int
    quantity: int

class DeleteCartItemRequest(BaseModel):
    user_id: str
    item_id: int
    restaurant_name: str | None = None

class ClearCartRequest(BaseModel):
    user_id: str
    restaurant_name: str | None = None

def rows_to_list(rows):
    return [{"item_id": r.item_id, "quantity": r.quantity, "price": r.price, "name": r.name, "restaurant_name": r.restaurant_name, "add_ons": json.loads(r.add_ons) if r.add_ons else []} for r in rows]

@app.post("/cart/add")
async def add_to_cart(request: AddToCartRequest, db: Session = Depends(get_db)):
    item = request.item
    existing = db.query(CartRow).filter(CartRow.user_id == request.user_id, CartRow.item_id == item.item_id).first()
    if existing:
        existing.quantity += item.quantity
        existing.price = item.price
        if item.name: existing.name = item.name
        if item.restaurant_name: existing.restaurant_name = item.restaurant_name
        if item.add_ons: existing.add_ons = json.dumps(item.add_ons)
    else:
        db.add(CartRow(user_id=request.user_id, item_id=item.item_id, quantity=item.quantity, price=item.price, name=item.name, restaurant_name=item.restaurant_name, add_ons=json.dumps(item.add_ons)))
    db.commit()
    rows = db.query(CartRow).filter(CartRow.user_id == request.user_id).all()
    return {"message": "Item added/updated", "cart": rows_to_list(rows)}

@app.get("/cart")
async def get_cart(user_id: str, db: Session = Depends(get_db)):
    rows = db.query(CartRow).filter(CartRow.user_id == user_id).all()
    return {"cart": rows_to_list(rows)}

@app.post("/cart/update")
async def update_cart(req: UpdateCartRequest, db: Session = Depends(get_db)):
    row = db.query(CartRow).filter(CartRow.user_id == req.user_id, CartRow.item_id == req.item_id).first()
    if row:
        if req.quantity <= 0: db.delete(row)
        else: row.quantity = req.quantity
        db.commit()
    rows = db.query(CartRow).filter(CartRow.user_id == req.user_id).all()
    return {"message": "Cart updated", "cart": rows_to_list(rows)}

@app.post("/cart/delete")
async def delete_from_cart(req: DeleteCartItemRequest, db: Session = Depends(get_db)):
    db.query(CartRow).filter(CartRow.user_id == req.user_id, CartRow.item_id == req.item_id).delete()
    db.commit()
    rows = db.query(CartRow).filter(CartRow.user_id == req.user_id).all()
    return {"message": "Item deleted", "cart": rows_to_list(rows)}

@app.post("/cart/clear")
async def clear_cart(req: ClearCartRequest, db: Session = Depends(get_db)):
    if req.restaurant_name:
        db.query(CartRow).filter(CartRow.user_id == req.user_id, CartRow.restaurant_name == req.restaurant_name).delete()
    else:
        db.query(CartRow).filter(CartRow.user_id == req.user_id).delete()
    db.commit()
    rows = db.query(CartRow).filter(CartRow.user_id == req.user_id).all()
    return {"message": "Cart cleared", "cart": rows_to_list(rows)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)
