from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Table, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
import io, csv, json
from sqlalchemy.orm import sessionmaker, Session, relationship
from dotenv import load_dotenv
import os, uvicorn

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../../.env'))
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres@localhost:5432/fooddyyy")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

redis_client = None
try:
    import redis as redis_module
    redis_client = redis_module.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2, socket_timeout=2)
    redis_client.ping()
except Exception:
    redis_client = None

def cache_get(key: str, ttl: int = 300):
    if redis_client is None: return None
    try: return redis_client.get(key)
    except: return None

def cache_set(key: str, value: str, ttl: int = 300):
    if redis_client is None: return
    try: redis_client.setex(key, ttl, value)
    except: pass

def cache_delete(pattern: str):
    if redis_client is None: return
    try:
        for key in redis_client.scan_iter(match=pattern):
            redis_client.delete(key)
    except: pass

CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))

app = FastAPI(title="Restaurant Service")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

if DATABASE_URL.startswith("postgresql"):
    engine = create_engine(DATABASE_URL, pool_size=10, max_overflow=20, pool_pre_ping=True)
else:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Restaurant(Base):
    __tablename__ = "restaurants"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    description = Column(String)
    image = Column(String)
    delivery_time = Column(String)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    restaurant_type = Column(String, nullable=True)  # veg, nonveg, egg
    address = Column(String, nullable=True)
    is_open = Column(Boolean, default=True)
    open_time = Column(String, nullable=True)
    close_time = Column(String, nullable=True)
    available_days = Column(String, nullable=True)
    packing_charge = Column(Float, default=0)
    tax_percent = Column(Float, default=0)
    tax_type = Column(String, default='forward')  # 'forward' or 'backward'

class MenuItem(Base):
    __tablename__ = "menu_items"
    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, index=True)
    name = Column(String)
    price = Column(Float)
    image = Column(String)
    is_veg = Column(Boolean, default=False)
    is_egg = Column(Boolean, default=False)
    is_available = Column(Boolean, default=True)
    category = Column(String, nullable=True)
    description = Column(String, nullable=True)
    snooze_until = Column(DateTime, nullable=True)
    start_time = Column(String, nullable=True)
    end_time = Column(String, nullable=True)
    packing_charge = Column(Float, default=0)
    tax_percent = Column(Float, default=0)

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, index=True)
    name = Column(String)
    start_time = Column(String, nullable=True)
    end_time = Column(String, nullable=True)
    is_available = Column(Boolean, default=True)
    snooze_until = Column(DateTime, nullable=True)
    saved_item_states = Column(String, nullable=True)

class AddOn(Base):
    __tablename__ = "add_ons"
    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, index=True)
    name = Column(String)
    price = Column(Float)
    is_veg = Column(Boolean, default=True)
    is_egg = Column(Boolean, default=False)
    is_available = Column(Boolean, default=True)
    category = Column(String, nullable=True)

class Combo(Base):
    __tablename__ = "combos"
    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, index=True)
    name = Column(String)
    price = Column(Float)
    original_price = Column(Float, default=0)
    is_available = Column(Boolean, default=True)
    image = Column(String, default="")

class ComboItem(Base):
    __tablename__ = "combo_items"
    id = Column(Integer, primary_key=True, index=True)
    combo_id = Column(Integer, ForeignKey("combos.id"))
    item_id = Column(Integer, ForeignKey("menu_items.id"))
    quantity = Column(Integer, default=1)

class PromoCode(Base):
    __tablename__ = "promo_codes"
    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, index=True)
    code = Column(String, index=True)
    discount_percent = Column(Float)
    description = Column(String, nullable=True)
    min_order_amount = Column(Float, default=0)
    max_discount_value = Column(Float, default=0)
    discount_basis = Column(String, default='cart_total')
    discount_type = Column(String, default='percent')
    is_active = Column(Boolean, default=True)
    max_uses = Column(Integer, nullable=True)
    current_uses = Column(Integer, default=0)
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

item_add_ons = Table(
    "item_add_ons", Base.metadata,
    Column("id", Integer, primary_key=True, index=True),
    Column("item_id", Integer, ForeignKey("menu_items.id")),
    Column("add_on_id", Integer, ForeignKey("add_ons.id")),
)

class MenuItemPayload(BaseModel):
    restaurant_id: int
    name: str
    price: float
    image: str = ""
    is_veg: bool = False
    is_egg: bool = False
    is_available: bool = True
    category: str | None = None
    description: str | None = None
    snooze_until: datetime | None = None
    start_time: str | None = None
    end_time: str | None = None
    packing_charge: float = 0
    tax_percent: float = 0

class CategoryPayload(BaseModel):
    restaurant_id: int
    name: str
    start_time: str | None = None
    end_time: str | None = None
    is_available: bool = True
    snooze_until: datetime | None = None

class AddOnPayload(BaseModel):
    restaurant_id: int
    name: str
    price: float
    is_veg: bool = True
    is_egg: bool = False
    is_available: bool = True
    category: str | None = None

class ComboPayload(BaseModel):
    restaurant_id: int
    name: str
    price: float
    original_price: float = 0
    is_available: bool = True
    image: str = ""
    item_ids: list[int] = []

class ItemAddOnsPayload(BaseModel):
    add_on_ids: list[int]

class SpendSaveRule(Base):
    __tablename__ = "upsell_rules"
    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, index=True)
    name = Column(String)
    rule_type = Column(String)  # "cart", "checkout"
    min_cart_value = Column(Float, nullable=True)  # minimum cart to show offer
    target_cart_value = Column(Float)  # unlock when cart reaches this
    reward_type = Column(String)  # "discount_percent", "free_item", "free_delivery"
    reward_value = Column(Float, default=0)  # % off if discount_percent
    discount_scope = Column(String, default='all')  # "all", "category", "items" (for discount_percent)
    discount_scope_value = Column(String, nullable=True)  # category name or comma-separated item IDs
    reward_item_name = Column(String, nullable=True)  # display name e.g. "Free Coke"
    message = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)
    time_from = Column(String, nullable=True)
    time_until = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class BulkDiscount(Base):
    __tablename__ = "bulk_discounts"
    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, index=True)
    name = Column(String)
    scope = Column(String)  # "all", "category", "items"
    scope_value = Column(String, nullable=True)  # category name or comma-separated item IDs
    discount_type = Column(String)  # "percent" or "flat"
    discount_value = Column(Float)
    is_active = Column(Boolean, default=True)
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)
    time_from = Column(String, nullable=True)  # e.g. "14:00"
    time_until = Column(String, nullable=True)  # e.g. "17:00"
    created_at = Column(DateTime, default=datetime.utcnow)

class PromoCodePayload(BaseModel):
    restaurant_id: int
    code: str
    discount_percent: float
    description: str | None = None
    min_order_amount: float = 0
    max_discount_value: float = 0
    discount_basis: str = 'cart_total'
    discount_type: str = 'percent'
    is_active: bool = True
    max_uses: int | None = None
    valid_from: str | None = None
    valid_until: str | None = None

class SpendSavePayload(BaseModel):
    restaurant_id: int
    name: str
    rule_type: str
    min_cart_value: float | None = None
    target_cart_value: float
    reward_type: str
    reward_value: float = 0
    discount_scope: str = 'all'
    discount_scope_value: str | None = None
    reward_item_name: str | None = None
    message: str | None = None
    is_active: bool = True
    valid_from: str | None = None
    valid_until: str | None = None
    time_from: str | None = None
    time_until: str | None = None

class BulkDiscountPayload(BaseModel):
    restaurant_id: int
    name: str
    scope: str
    scope_value: str | None = None
    discount_type: str
    discount_value: float
    is_active: bool = True
    valid_from: str | None = None
    valid_until: str | None = None
    time_from: str | None = None
    time_until: str | None = None

class RestaurantUpdatePayload(BaseModel):
    name: str | None = None
    description: str | None = None
    image: str | None = None
    delivery_time: str | None = None
    restaurant_type: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    is_open: bool | None = None
    open_time: str | None = None
    close_time: str | None = None
    available_days: str | None = None
    packing_charge: float | None = None
    tax_percent: float | None = None
    tax_type: str | None = None

Base.metadata.create_all(bind=engine)

# Migrate: add missing columns to existing tables
def run_migrations():
    import sqlalchemy as sa
    inspector = sa.inspect(engine)
    menu_cols = [c['name'] for c in inspector.get_columns('menu_items')]
    promo_cols = [c['name'] for c in inspector.get_columns('promo_codes')] if inspector.has_table('promo_codes') else []
    rest_cols = [c['name'] for c in inspector.get_columns('restaurants')]
    with engine.connect() as conn:
        if 'packing_charge' not in menu_cols:
            conn.execute(sa.text("ALTER TABLE menu_items ADD COLUMN packing_charge FLOAT DEFAULT 0"))
        if 'tax_percent' not in menu_cols:
            conn.execute(sa.text("ALTER TABLE menu_items ADD COLUMN tax_percent FLOAT DEFAULT 0"))
        if not inspector.has_table('promo_codes'):
            PromoCode.__table__.create(engine)
        if 'discount_basis' not in promo_cols:
            conn.execute(sa.text("ALTER TABLE promo_codes ADD COLUMN discount_basis VARCHAR DEFAULT 'cart_total'"))
        if 'discount_type' not in promo_cols:
            conn.execute(sa.text("ALTER TABLE promo_codes ADD COLUMN discount_type VARCHAR DEFAULT 'percent'"))
        if 'max_discount_value' not in promo_cols:
            conn.execute(sa.text("ALTER TABLE promo_codes ADD COLUMN max_discount_value FLOAT DEFAULT 0"))
        if 'packing_charge' not in rest_cols:
            conn.execute(sa.text("ALTER TABLE restaurants ADD COLUMN packing_charge FLOAT DEFAULT 0"))
        if 'tax_percent' not in rest_cols:
            conn.execute(sa.text("ALTER TABLE restaurants ADD COLUMN tax_percent FLOAT DEFAULT 0"))
        if 'tax_type' not in rest_cols:
            conn.execute(sa.text("ALTER TABLE restaurants ADD COLUMN tax_type VARCHAR DEFAULT 'forward'"))
            conn.commit()
        if not inspector.has_table('upsell_rules'):
            SpendSaveRule.__table__.create(engine)
        else:
            ur_cols = [c['name'] for c in inspector.get_columns('upsell_rules')]
            if 'time_from' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN time_from VARCHAR"))
            if 'time_until' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN time_until VARCHAR"))
            if 'rule_type' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN rule_type VARCHAR DEFAULT 'cart'"))
            if 'min_cart_value' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN min_cart_value FLOAT"))
            if 'target_cart_value' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN target_cart_value FLOAT DEFAULT 0"))
            if 'reward_item_name' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN reward_item_name VARCHAR"))
            if 'discount_scope' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN discount_scope VARCHAR DEFAULT 'all'"))
            if 'discount_scope_value' not in ur_cols:
                conn.execute(sa.text("ALTER TABLE upsell_rules ADD COLUMN discount_scope_value VARCHAR"))
            conn.commit()
        if not inspector.has_table('bulk_discounts'):
            BulkDiscount.__table__.create(engine)
        else:
            bd_cols = [c['name'] for c in inspector.get_columns('bulk_discounts')]
            if 'time_from' not in bd_cols:
                conn.execute(sa.text("ALTER TABLE bulk_discounts ADD COLUMN time_from VARCHAR"))
            if 'time_until' not in bd_cols:
                conn.execute(sa.text("ALTER TABLE bulk_discounts ADD COLUMN time_until VARCHAR"))
            conn.commit()

run_migrations()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

COORDS = {1:(12.9540,77.5140), 2:(12.9558,77.5162), 3:(12.9521,77.5118), 4:(12.9575,77.5195), 5:(12.9505,77.5080), 6:(12.9562,77.5230), 7:(12.9530,77.5155)}

def seed(db: Session):
    from sqlalchemy import text, inspect, func
    inspector = inspect(db.bind)
    cols = [c['name'] for c in inspector.get_columns('menu_items')]
    if 'category' not in cols:
        db.execute(text("ALTER TABLE menu_items ADD COLUMN category VARCHAR"))
        db.commit()
    if 'is_egg' not in cols:
        db.execute(text("ALTER TABLE menu_items ADD COLUMN is_egg BOOLEAN DEFAULT FALSE"))
        db.commit()
    if 'description' not in cols:
        db.execute(text("ALTER TABLE menu_items ADD COLUMN description VARCHAR"))
        db.commit()
    if 'snooze_until' not in cols:
        db.execute(text("ALTER TABLE menu_items ADD COLUMN snooze_until TIMESTAMP"))
        db.commit()
    if 'start_time' not in cols:
        db.execute(text("ALTER TABLE menu_items ADD COLUMN start_time VARCHAR"))
        db.commit()
    if 'end_time' not in cols:
        db.execute(text("ALTER TABLE menu_items ADD COLUMN end_time VARCHAR"))
        db.commit()
    cat_cols = [c['name'] for c in inspector.get_columns('categories')]
    if 'start_time' not in cat_cols:
        db.execute(text("ALTER TABLE categories ADD COLUMN start_time VARCHAR"))
        db.commit()
    if 'end_time' not in cat_cols:
        db.execute(text("ALTER TABLE categories ADD COLUMN end_time VARCHAR"))
        db.commit()
    if 'is_available' not in cat_cols:
        db.execute(text("ALTER TABLE categories ADD COLUMN is_available BOOLEAN DEFAULT TRUE"))
        db.commit()
    if 'snooze_until' not in cat_cols:
        db.execute(text("ALTER TABLE categories ADD COLUMN snooze_until TIMESTAMP"))
        db.commit()
    if 'saved_item_states' not in cat_cols:
        db.execute(text("ALTER TABLE categories ADD COLUMN saved_item_states VARCHAR"))
        db.commit()
    if db.query(Category).count() == 0:
        for r in db.query(Restaurant).all():
            cats = set()
            for item in db.query(MenuItem).filter(MenuItem.restaurant_id == r.id).all():
                if item.category:
                    cats.add(item.category)
            for c in cats:
                db.add(Category(restaurant_id=r.id, name=c))
        db.commit()
    if 'is_available' not in cols:
        db.execute(text("ALTER TABLE menu_items ADD COLUMN is_available BOOLEAN DEFAULT TRUE"))
        db.commit()
    rest_cols = [c['name'] for c in inspector.get_columns('restaurants')]
    if 'address' not in rest_cols:
        db.execute(text("ALTER TABLE restaurants ADD COLUMN address VARCHAR"))
        db.commit()
    if 'is_open' not in rest_cols:
        db.execute(text("ALTER TABLE restaurants ADD COLUMN is_open BOOLEAN DEFAULT TRUE"))
        db.commit()
    if 'open_time' not in rest_cols:
        db.execute(text("ALTER TABLE restaurants ADD COLUMN open_time VARCHAR DEFAULT '09:00 AM'"))
        db.commit()
    if 'close_time' not in rest_cols:
        db.execute(text("ALTER TABLE restaurants ADD COLUMN close_time VARCHAR DEFAULT '11:00 PM'"))
        db.commit()
    rest_cols = [c['name'] for c in inspector.get_columns('restaurants')]
    if 'available_days' not in rest_cols:
        db.execute(text("ALTER TABLE restaurants ADD COLUMN available_days VARCHAR"))
        db.commit()
    # migrate old closed_days data to available_days if needed
    if 'closed_days' in rest_cols and 'available_days' in rest_cols:
        db.execute(text("UPDATE restaurants SET available_days = '' WHERE available_days IS NULL"))
        db.commit()
    addon_cols = [c['name'] for c in inspector.get_columns('add_ons')]
    if 'category' not in addon_cols:
        db.execute(text("ALTER TABLE add_ons ADD COLUMN category VARCHAR"))
        db.commit()
    if 'is_egg' not in addon_cols:
        db.execute(text("ALTER TABLE add_ons ADD COLUMN is_egg BOOLEAN DEFAULT FALSE"))
        db.commit()

    addresses = {1:"123, MG Road, Bangalore - 560001",2:"456, Brigade Road, Bangalore - 560002",3:"789, Commercial Street, Bangalore - 560003",4:"321, Indiranagar, Bangalore - 560004",5:"654, Koramangala, Bangalore - 560005",6:"987, JP Nagar, Bangalore - 560006",7:"147, BTM Layout, Bangalore - 560007"}
    for r in db.query(Restaurant).all():
        if not r.address and r.id in addresses:
            r.address = addresses[r.id]
    db.commit()
    timings = {1:("11:00 AM","11:00 PM"),2:("10:00 AM","10:00 PM"),3:("11:00 AM","11:30 PM"),4:("10:30 AM","10:30 PM"),5:("11:00 AM","11:00 PM"),6:("09:00 AM","10:00 PM"),7:("10:00 AM","11:30 PM")}
    for r in db.query(Restaurant).all():
        if r.id in timings:
            if not r.open_time or r.open_time == '09:00 AM':
                r.open_time = timings[r.id][0]
            if not r.close_time or r.close_time == '11:00 PM':
                r.close_time = timings[r.id][1]
    db.commit()

    max_id = db.query(func.max(MenuItem.id)).scalar() or 0
    db.execute(text(f"ALTER SEQUENCE menu_items_id_seq RESTART WITH {max_id + 1}"))
    db.commit()

    for r in db.query(Restaurant).all():
        if r.id in COORDS:
            r.latitude, r.longitude = COORDS[r.id]
    db.commit()
    if db.query(Restaurant).count() >= 7 and db.query(MenuItem).count() >= 44:
        return
    db.query(MenuItem).delete()
    db.query(Restaurant).delete()
    db.commit()
    db.add_all([
        Restaurant(id=1, name="Restaurant 1", description="Tandoor & Biryani", image="https://www.themealdb.com/images/media/meals/x0lk931587671540.jpg", delivery_time="30-45 min", latitude=12.9540, longitude=77.5140, restaurant_type="nonveg", address="123, MG Road, Bangalore - 560001", open_time="11:00 AM", close_time="11:00 PM"),
        Restaurant(id=2, name="Restaurant 2", description="Burger Joint", image="https://www.themealdb.com/images/media/meals/44bzep1761848278.jpg", delivery_time="25-40 min", latitude=12.9558, longitude=77.5162, restaurant_type="nonveg", address="456, Brigade Road, Bangalore - 560002", open_time="10:00 AM", close_time="10:00 PM"),
        Restaurant(id=3, name="Restaurant 3", description="Pizza Place", image="https://www.themealdb.com/images/media/meals/g046bb1663960946.jpg", delivery_time="35-50 min", latitude=12.9521, longitude=77.5118, restaurant_type="veg", address="789, Commercial Street, Bangalore - 560003", open_time="11:00 AM", close_time="11:30 PM"),
        Restaurant(id=4, name="Restaurant 4", description="Wok & Roll", image="https://www.themealdb.com/images/media/meals/uvuyxu1503067369.jpg", delivery_time="20-35 min", latitude=12.9575, longitude=77.5195, restaurant_type="veg", address="321, Indiranagar, Bangalore - 560004", open_time="10:30 AM", close_time="10:30 PM"),
        Restaurant(id=5, name="Restaurant 5", description="Rolls & Shawarma", image="https://www.themealdb.com/images/media/meals/sutysw1468247559.jpg", delivery_time="30-45 min", latitude=12.9505, longitude=77.5080, restaurant_type="veg", address="654, Koramangala, Bangalore - 560005", open_time="11:00 AM", close_time="11:00 PM"),
        Restaurant(id=6, name="Restaurant 6", description="Soup & Starters", image="https://www.themealdb.com/images/media/meals/llcbn01574260722.jpg", delivery_time="25-35 min", latitude=12.9562, longitude=77.5230, restaurant_type="veg", address="987, JP Nagar, Bangalore - 560006", open_time="09:00 AM", close_time="10:00 PM"),
        Restaurant(id=7, name="Restaurant 7", description="Chill & Desserts", image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", delivery_time="15-25 min", latitude=12.9530, longitude=77.5155, restaurant_type="veg", address="147, BTM Layout, Bangalore - 560007", open_time="10:00 AM", close_time="11:30 PM"),
    ])
    db.add_all([
        MenuItem(id=1,  restaurant_id=1, name="Bbq - Mushroom Tikka",  price=180, image="https://www.themealdb.com/images/media/meals/x0lk931587671540.jpg", is_veg=True, category="BBQ"),
        MenuItem(id=2,  restaurant_id=1, name="Bbq - Paneer Tikka",    price=200, image="https://www.themealdb.com/images/media/meals/lrfdwz1764438393.jpg", is_veg=True, category="BBQ"),
        MenuItem(id=3,  restaurant_id=1, name="Bbq - Chicken Tikka",   price=220, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=False, category="BBQ"),
        MenuItem(id=4,  restaurant_id=1, name="Chicken Manchuri",      price=190, image="https://www.themealdb.com/images/media/meals/x0lk931587671540.jpg", is_veg=False, category="Non-Veg Starters"),
        MenuItem(id=5,  restaurant_id=1, name="Chilli Chicken",        price=210, image="https://www.themealdb.com/images/media/meals/lrfdwz1764438393.jpg", is_veg=False, category="Non-Veg Starters"),
        MenuItem(id=6,  restaurant_id=1, name="Chicken Biryani",       price=250, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=False, category="Biryani"),

        MenuItem(id=7,  restaurant_id=2, name="Veg Burger",            price=80,  image="https://www.themealdb.com/images/media/meals/44bzep1761848278.jpg", is_veg=True, category="Burger"),
        MenuItem(id=8,  restaurant_id=2, name="Veg Cheese Burger",     price=100, image="https://www.themealdb.com/images/media/meals/lgmnff1763789847.jpg", is_veg=True, category="Burger"),
        MenuItem(id=9,  restaurant_id=2, name="Chicken Burger",        price=120, image="https://www.themealdb.com/images/media/meals/uuuspp1511297945.jpg", is_veg=False, category="Burger"),
        MenuItem(id=10, restaurant_id=2, name="Chicken Cheese Burger", price=140, image="https://www.themealdb.com/images/media/meals/44bzep1761848278.jpg", is_veg=False, category="Burger"),
        MenuItem(id=11, restaurant_id=2, name="Gobi Manchurian",       price=110, image="https://www.themealdb.com/images/media/meals/lgmnff1763789847.jpg", is_veg=True, category="Veg Starters"),
        MenuItem(id=12, restaurant_id=2, name="Veg Biryani",           price=180, image="https://www.themealdb.com/images/media/meals/uuuspp1511297945.jpg", is_veg=True, category="Biryani"),

        MenuItem(id=13, restaurant_id=3, name="Cheese Pizza",          price=150, image="https://www.themealdb.com/images/media/meals/g046bb1663960946.jpg", is_veg=True, category="Pizza"),
        MenuItem(id=14, restaurant_id=3, name="Cheese Corn Pizza",     price=170, image="https://www.themealdb.com/images/media/meals/g046bb1663960946.jpg", is_veg=True, category="Pizza"),
        MenuItem(id=15, restaurant_id=3, name="Tandoori Paneer Pizza", price=200, image="https://www.themealdb.com/images/media/meals/g046bb1663960946.jpg", is_veg=True, category="Pizza"),
        MenuItem(id=16, restaurant_id=3, name="Tandoori Chicken Pizza",price=220, image="https://www.themealdb.com/images/media/meals/g046bb1663960946.jpg", is_veg=False, category="Pizza"),

        MenuItem(id=17, restaurant_id=4, name="Veg Fried Rice",        price=120, image="https://www.themealdb.com/images/media/meals/uvuyxu1503067369.jpg", is_veg=True, category="Fried Rice"),
        MenuItem(id=18, restaurant_id=4, name="Paneer Fried Rice",     price=140, image="https://www.themealdb.com/images/media/meals/ypxvwv1505333929.jpg", is_veg=True, category="Fried Rice"),
        MenuItem(id=19, restaurant_id=4, name="Mushroom Fried Rice",   price=130, image="https://www.themealdb.com/images/media/meals/uvuyxu1503067369.jpg", is_veg=True, category="Fried Rice"),
        MenuItem(id=20, restaurant_id=4, name="Veg Noodles",           price=110, image="https://www.themealdb.com/images/media/meals/ypxvwv1505333929.jpg", is_veg=True, category="Noodles"),
        MenuItem(id=21, restaurant_id=4, name="Paneer Noodles",        price=140, image="https://www.themealdb.com/images/media/meals/uvuyxu1503067369.jpg", is_veg=True, category="Noodles"),
        MenuItem(id=22, restaurant_id=4, name="Mushroom Noodles",      price=120, image="https://www.themealdb.com/images/media/meals/uvuyxu1503067369.jpg", is_veg=True, category="Noodles"),
        MenuItem(id=23, restaurant_id=4, name="Veg Biryani",           price=170, image="https://www.themealdb.com/images/media/meals/uvuyxu1503067369.jpg", is_veg=True, category="Biryani"),

        MenuItem(id=24, restaurant_id=5, name="Mix Veg Roll",          price=80,  image="https://www.themealdb.com/images/media/meals/sutysw1468247559.jpg", is_veg=True, category="Rolls"),
        MenuItem(id=25, restaurant_id=5, name="Paneer Roll",           price=140, image="https://www.themealdb.com/images/media/meals/sutysw1468247559.jpg", is_veg=True, category="Rolls"),
        MenuItem(id=26, restaurant_id=5, name="Veg Shawarma",          price=130, image="https://www.themealdb.com/images/media/meals/sutysw1468247559.jpg", is_veg=True, category="Shawarma"),
        MenuItem(id=27, restaurant_id=5, name="Baby Corn Manchuri",    price=120, image="https://www.themealdb.com/images/media/meals/sutysw1468247559.jpg", is_veg=True, category="Veg Starters"),
        MenuItem(id=28, restaurant_id=5, name="Gobi 65",               price=150, image="https://www.themealdb.com/images/media/meals/sutysw1468247559.jpg", is_veg=True, category="Veg Starters"),
        MenuItem(id=29, restaurant_id=5, name="Hyderabadi Veg Biryani",price=200, image="https://www.themealdb.com/images/media/meals/sutysw1468247559.jpg", is_veg=True, category="Biryani"),

        MenuItem(id=30, restaurant_id=6, name="Veg - Sweetcorn Soup",      price=90,  image="https://www.themealdb.com/images/media/meals/llcbn01574260722.jpg", is_veg=True, category="Soups"),
        MenuItem(id=31, restaurant_id=6, name="Chicken - Manchow Soup",    price=110, image="https://www.themealdb.com/images/media/meals/llcbn01574260722.jpg", is_veg=False, category="Soups"),
        MenuItem(id=32, restaurant_id=6, name="Veg - Lemon Coriander Soup",price=85,  image="https://www.themealdb.com/images/media/meals/llcbn01574260722.jpg", is_veg=True, category="Soups"),
        MenuItem(id=33, restaurant_id=6, name="Paneer Manchuri",           price=130, image="https://www.themealdb.com/images/media/meals/llcbn01574260722.jpg", is_veg=True, category="Veg Starters"),
        MenuItem(id=34, restaurant_id=6, name="Mushroom Manchurian",       price=120, image="https://www.themealdb.com/images/media/meals/llcbn01574260722.jpg", is_veg=True, category="Veg Starters"),
        MenuItem(id=35, restaurant_id=6, name="Paneer Biryani",            price=190, image="https://www.themealdb.com/images/media/meals/llcbn01574260722.jpg", is_veg=True, category="Biryani"),

        MenuItem(id=36, restaurant_id=7, name="Vanilla Milk Shake",     price=100, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Milkshakes"),
        MenuItem(id=37, restaurant_id=7, name="Strawberry Milk Shake",  price=110, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Milkshakes"),
        MenuItem(id=38, restaurant_id=7, name="Mango Milk Shake",       price=120, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Milkshakes"),
        MenuItem(id=39, restaurant_id=7, name="Chocolate Milk Shake",   price=130, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Milkshakes"),
        MenuItem(id=40, restaurant_id=7, name="Brownie Ice Cream",      price=150, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Desserts"),
        MenuItem(id=41, restaurant_id=7, name="Choco Fudge",            price=140, image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Desserts"),
        MenuItem(id=42, restaurant_id=7, name="Jamoon Delight",         price=90,  image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Desserts"),
        MenuItem(id=43, restaurant_id=7, name="Water 1/2 Ltr",          price=20,  image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Others"),
        MenuItem(id=44, restaurant_id=7, name="Water 1 Ltr",            price=30,  image="https://www.themealdb.com/images/media/meals/sywwoj1511461066.jpg", is_veg=True, category="Others"),
    ])
    db.commit()

with SessionLocal() as db:
    seed(db)

@app.get("/promos/{restaurant_id}")
async def get_promos(restaurant_id: int, db: Session = Depends(get_db)):
    cached = cache_get(f"promos:{restaurant_id}")
    if cached: return json.loads(cached)
    rows = db.query(PromoCode).filter(PromoCode.restaurant_id == restaurant_id).all()
    data = {"promos": [{"id": p.id, "restaurant_id": p.restaurant_id, "code": p.code, "discount_percent": p.discount_percent, "description": p.description or '', "min_order_amount": p.min_order_amount, "max_discount_value": p.max_discount_value or 0, "discount_basis": p.discount_basis or 'cart_total', "discount_type": p.discount_type or 'percent', "is_active": p.is_active, "max_uses": p.max_uses, "current_uses": p.current_uses, "valid_from": p.valid_from.isoformat() if p.valid_from else None, "valid_until": p.valid_until.isoformat() if p.valid_until else None, "created_at": p.created_at.isoformat() if p.created_at else None} for p in rows]}
    cache_set(f"promos:{restaurant_id}", json.dumps(data), CACHE_TTL)
    return data

@app.post("/promos")
async def create_promo(payload: PromoCodePayload, db: Session = Depends(get_db)):
    try:
        promo = PromoCode(
            restaurant_id=payload.restaurant_id,
            code=payload.code.upper(),
            discount_percent=payload.discount_percent,
            description=payload.description,
            min_order_amount=payload.min_order_amount,
            max_discount_value=payload.max_discount_value,
            discount_basis=payload.discount_basis or 'cart_total',
            discount_type=payload.discount_type or 'percent',
            is_active=payload.is_active,
            max_uses=payload.max_uses,
            valid_from=datetime.fromisoformat(payload.valid_from) if payload.valid_from else None,
            valid_until=datetime.fromisoformat(payload.valid_until) if payload.valid_until else None,
        )
        db.add(promo)
        db.commit()
        db.refresh(promo)
        cache_delete(f"promos:{payload.restaurant_id}")
        return {"promo": {"id": promo.id, "restaurant_id": promo.restaurant_id, "code": promo.code, "discount_percent": promo.discount_percent, "description": promo.description or '', "min_order_amount": promo.min_order_amount, "max_discount_value": promo.max_discount_value or 0, "discount_basis": promo.discount_basis or 'cart_total', "discount_type": promo.discount_type or 'percent', "is_active": promo.is_active, "max_uses": promo.max_uses, "current_uses": promo.current_uses, "valid_from": promo.valid_from.isoformat() if promo.valid_from else None, "valid_until": promo.valid_until.isoformat() if promo.valid_until else None}}
    except Exception as e:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=500, content={"error": f"Promo create failed: {str(e)}"})

@app.post("/promos/{promo_id}")
async def update_promo(promo_id: int, payload: PromoCodePayload, db: Session = Depends(get_db)):
    promo = db.query(PromoCode).filter(PromoCode.id == promo_id).first()
    if not promo:
        raise HTTPException(status_code=404, detail="Promo not found")
    promo.code = payload.code.upper()
    promo.discount_percent = payload.discount_percent
    promo.description = payload.description
    promo.min_order_amount = payload.min_order_amount
    promo.max_discount_value = payload.max_discount_value
    promo.discount_basis = payload.discount_basis or 'cart_total'
    promo.discount_type = payload.discount_type or 'percent'
    promo.is_active = payload.is_active
    promo.max_uses = payload.max_uses
    promo.valid_from = datetime.fromisoformat(payload.valid_from) if payload.valid_from else None
    promo.valid_until = datetime.fromisoformat(payload.valid_until) if payload.valid_until else None
    db.commit()
    db.refresh(promo)
    cache_delete(f"promos:{payload.restaurant_id}")
    return {"promo": {"id": promo.id, "restaurant_id": promo.restaurant_id, "code": promo.code, "discount_percent": promo.discount_percent, "description": promo.description or '', "min_order_amount": promo.min_order_amount, "max_discount_value": promo.max_discount_value or 0, "discount_basis": promo.discount_basis or 'cart_total', "discount_type": promo.discount_type or 'percent', "is_active": promo.is_active, "max_uses": promo.max_uses, "current_uses": promo.current_uses, "valid_from": promo.valid_from.isoformat() if promo.valid_from else None, "valid_until": promo.valid_until.isoformat() if promo.valid_until else None}}

class PromoCodeTogglePayload(BaseModel):
    is_active: bool

@app.post("/promos/{promo_id}/toggle")
async def toggle_promo(promo_id: int, payload: PromoCodeTogglePayload, db: Session = Depends(get_db)):
    promo = db.query(PromoCode).filter(PromoCode.id == promo_id).first()
    if not promo:
        raise HTTPException(status_code=404, detail="Promo not found")
    promo.is_active = payload.is_active
    db.commit()
    db.refresh(promo)
    cache_delete(f"promos:{promo.restaurant_id}")
    return {"promo": {"id": promo.id, "restaurant_id": promo.restaurant_id, "code": promo.code, "discount_percent": promo.discount_percent, "description": promo.description or '', "min_order_amount": promo.min_order_amount, "max_discount_value": promo.max_discount_value or 0, "discount_basis": promo.discount_basis or 'cart_total', "discount_type": promo.discount_type or 'percent', "is_active": promo.is_active, "max_uses": promo.max_uses, "current_uses": promo.current_uses, "valid_from": promo.valid_from.isoformat() if promo.valid_from else None, "valid_until": promo.valid_until.isoformat() if promo.valid_until else None}}

@app.post("/promos/{promo_id}/delete")
async def delete_promo(promo_id: int, db: Session = Depends(get_db)):
    promo = db.query(PromoCode).filter(PromoCode.id == promo_id).first()
    if not promo:
        raise HTTPException(status_code=404, detail="Promo not found")
    rid = promo.restaurant_id
    db.delete(promo)
    db.commit()
    cache_delete(f"promos:{rid}")
    return {"message": "Promo deleted"}

@app.get("/promo/{code}")
async def validate_promo(code: str, db: Session = Depends(get_db)):
    promo = db.query(PromoCode).filter(PromoCode.code == code.upper(), PromoCode.is_active == True).first()
    if promo and (promo.valid_until is None or promo.valid_until > datetime.utcnow()) and (promo.max_uses is None or promo.current_uses < promo.max_uses):
        return {"valid": True, "code": promo.code, "discount": promo.discount_percent, "desc": promo.description or '', "min_order": promo.min_order_amount, "max_discount": promo.max_discount_value or 0, "discount_basis": promo.discount_basis or 'cart_total', "discount_type": promo.discount_type or 'percent'}
    return {"valid": False}

@app.get("/restaurants")
async def get_restaurants(db: Session = Depends(get_db)):
    cached = cache_get("restaurants:all")
    if cached: return json.loads(cached)
    rows = db.query(Restaurant).all()
    data = {"restaurants": [{"id": r.id, "name": r.name, "description": r.description, "image": r.image, "delivery_time": r.delivery_time, "latitude": r.latitude, "longitude": r.longitude, "restaurant_type": r.restaurant_type, "is_open": r.is_open if r.is_open is not None else True, "open_time": r.open_time, "close_time": r.close_time, "available_days": r.available_days, "packing_charge": r.packing_charge or 0, "tax_percent": r.tax_percent or 0, "tax_type": r.tax_type or 'forward'} for r in rows]}
    cache_set("restaurants:all", json.dumps(data), CACHE_TTL)
    return data

def reactivate_snoozed(db: Session):
    now = datetime.utcnow()
    expired = db.query(MenuItem).filter(MenuItem.snooze_until.isnot(None), MenuItem.snooze_until <= now).all()
    for item in expired:
        item.is_available = True
        item.snooze_until = None
    if expired:
        db.commit()

@app.get("/menu/{restaurant_id}")
async def get_menu(restaurant_id: int, db: Session = Depends(get_db)):
    cached = cache_get(f"menu:{restaurant_id}")
    if cached: return json.loads(cached)
    rest = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not rest:
        return {"error": "Restaurant not found"}
    reactivate_snoozed(db)
    rows = db.query(MenuItem).filter(MenuItem.restaurant_id == restaurant_id).all()
    data = {"menu": [{"id": i.id, "name": i.name, "price": i.price, "image": i.image, "description": i.description or '', "restaurant_id": i.restaurant_id, "is_veg": i.is_veg, "is_egg": i.is_egg, "is_available": i.is_available, "snooze_until": i.snooze_until.isoformat() if i.snooze_until else None, "category": i.category, "start_time": i.start_time, "end_time": i.end_time, "packing_charge": i.packing_charge or 0, "tax_percent": i.tax_percent or 0} for i in rows]}
    cache_set(f"menu:{restaurant_id}", json.dumps(data), CACHE_TTL)
    return data

@app.post("/menu")
async def create_menu_item(payload: MenuItemPayload, db: Session = Depends(get_db)):
    rest = db.query(Restaurant).filter(Restaurant.id == payload.restaurant_id).first()
    if not rest:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    item = MenuItem(**payload.dict())
    db.add(item)
    db.commit()
    db.refresh(item)
    cache_delete(f"menu:{payload.restaurant_id}")
    return {"item": {"id": item.id, "name": item.name, "price": item.price, "image": item.image, "description": item.description or '', "restaurant_id": item.restaurant_id, "is_veg": item.is_veg, "is_egg": item.is_egg, "is_available": item.is_available, "snooze_until": item.snooze_until.isoformat() if item.snooze_until else None, "category": item.category, "start_time": item.start_time, "end_time": item.end_time, "packing_charge": item.packing_charge or 0, "tax_percent": item.tax_percent or 0}}

@app.post("/menu/{item_id}")
async def update_menu_item(item_id: int, payload: MenuItemPayload, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")
    for key, value in payload.dict().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    cache_delete(f"menu:{payload.restaurant_id}")
    return {"item": {"id": item.id, "name": item.name, "price": item.price, "image": item.image, "description": item.description or '', "restaurant_id": item.restaurant_id, "is_veg": item.is_veg, "is_egg": item.is_egg, "is_available": item.is_available, "snooze_until": item.snooze_until.isoformat() if item.snooze_until else None, "category": item.category, "start_time": item.start_time, "end_time": item.end_time, "packing_charge": item.packing_charge or 0, "tax_percent": item.tax_percent or 0}}

@app.post("/menu/{item_id}/delete")
async def delete_menu_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")
    rid = item.restaurant_id
    db.delete(item)
    db.commit()
    cache_delete(f"menu:{rid}")
    return {"message": "Menu item deleted"}

@app.post("/menu/upload-csv/{restaurant_id}")
async def upload_menu_csv(restaurant_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    rest = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not rest:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    content = await file.read()
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    added, errors = 0, []
    for row in reader:
        try:
            item = MenuItem(
                restaurant_id=restaurant_id,
                name=row["name"].strip(),
                price=float(row["price"]),
                category=row.get("category", "").strip() or None,
                image=row.get("image", "").strip() or "",
                is_veg=row.get("isveg", "yes").strip().lower() in ("yes", "true", "1"),
                is_egg=row.get("is_egg", "no").strip().lower() in ("yes", "true", "1"),
                is_available=row.get("isavailable", "yes").strip().lower() in ("yes", "true", "1"),
                packing_charge=float(row.get("packing_charge", 0) or 0),
                tax_percent=float(row.get("tax_percent", 0) or 0),
            )
            db.add(item)
            db.commit()
            added += 1
        except Exception as e:
            db.rollback()
            errors.append(f"Row {reader.line_num}: {e}")
    cache_delete(f"menu:{restaurant_id}")
    return {"added": added, "errors": errors}

@app.get("/categories/{restaurant_id}")
async def get_categories(restaurant_id: int, db: Session = Depends(get_db)):
    cached = cache_get(f"categories:{restaurant_id}")
    if cached: return json.loads(cached)
    rows = db.query(Category).filter(Category.restaurant_id == restaurant_id).all()
    data = {"categories": [{"id": c.id, "restaurant_id": c.restaurant_id, "name": c.name, "start_time": c.start_time, "end_time": c.end_time, "is_available": c.is_available, "snooze_until": c.snooze_until.isoformat() if c.snooze_until else None} for c in rows]}
    cache_set(f"categories:{restaurant_id}", json.dumps(data), CACHE_TTL)
    return data

@app.post("/categories")
async def create_category(payload: CategoryPayload, db: Session = Depends(get_db)):
    cat = Category(**payload.dict())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    cache_delete(f"categories:{payload.restaurant_id}")
    return {"category": {"id": cat.id, "restaurant_id": cat.restaurant_id, "name": cat.name, "start_time": cat.start_time, "end_time": cat.end_time, "is_available": cat.is_available, "snooze_until": cat.snooze_until.isoformat() if cat.snooze_until else None}}

@app.post("/categories/{category_id}")
async def update_category(category_id: int, payload: CategoryPayload, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    cat.name = payload.name
    cat.start_time = payload.start_time
    cat.end_time = payload.end_time
    cat.is_available = payload.is_available
    cat.snooze_until = payload.snooze_until
    db.commit()
    db.refresh(cat)
    cache_delete(f"categories:{payload.restaurant_id}")
    return {"category": {"id": cat.id, "restaurant_id": cat.restaurant_id, "name": cat.name, "start_time": cat.start_time, "end_time": cat.end_time, "is_available": cat.is_available, "snooze_until": cat.snooze_until.isoformat() if cat.snooze_until else None}}

class ToggleBody(BaseModel):
    snooze_until: datetime | None = None

@app.post("/categories/{category_id}/toggle")
async def toggle_category(category_id: int, body: ToggleBody = None, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    reactivate_snoozed(db)
    cat.is_available = not cat.is_available
    if body and body.snooze_until:
        cat.snooze_until = body.snooze_until
    items = db.query(MenuItem).filter(MenuItem.restaurant_id == cat.restaurant_id, MenuItem.category == cat.name).all()
    if not cat.is_available:
        saved = {}
        for item in items:
            saved[str(item.id)] = item.is_available
            item.is_available = False
        cat.saved_item_states = json.dumps(saved)
    else:
        if cat.saved_item_states:
            saved = json.loads(cat.saved_item_states)
            for item in items:
                item.is_available = saved.get(str(item.id), True)
            cat.saved_item_states = None
    db.commit()
    db.refresh(cat)
    cache_delete(f"categories:{cat.restaurant_id}")
    cache_delete(f"menu:{cat.restaurant_id}")
    return {"category": {"id": cat.id, "restaurant_id": cat.restaurant_id, "name": cat.name, "start_time": cat.start_time, "end_time": cat.end_time, "is_available": cat.is_available, "snooze_until": cat.snooze_until.isoformat() if cat.snooze_until else None}}

@app.post("/categories/{category_id}/delete")
async def delete_category(category_id: int, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    rid = cat.restaurant_id
    db.delete(cat)
    db.commit()
    cache_delete(f"categories:{rid}")
    return {"message": "Category deleted"}

@app.get("/add-ons/{restaurant_id}")
async def get_add_ons(restaurant_id: int, db: Session = Depends(get_db)):
    rows = db.query(AddOn).filter(AddOn.restaurant_id == restaurant_id).all()
    return {"add_ons": [{"id": a.id, "restaurant_id": a.restaurant_id, "name": a.name, "price": a.price, "is_veg": a.is_veg, "is_egg": a.is_egg, "is_available": a.is_available, "category": a.category} for a in rows]}

@app.post("/add-ons")
async def create_add_on(payload: AddOnPayload, db: Session = Depends(get_db)):
    a = AddOn(**payload.dict())
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"add_on": {"id": a.id, "restaurant_id": a.restaurant_id, "name": a.name, "price": a.price, "is_veg": a.is_veg, "is_egg": a.is_egg, "is_available": a.is_available, "category": a.category}}

@app.post("/add-ons/{add_on_id}")
async def update_add_on(add_on_id: int, payload: AddOnPayload, db: Session = Depends(get_db)):
    a = db.query(AddOn).filter(AddOn.id == add_on_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Add-on not found")
    for key, value in payload.dict().items():
        setattr(a, key, value)
    db.commit()
    db.refresh(a)
    return {"add_on": {"id": a.id, "restaurant_id": a.restaurant_id, "name": a.name, "price": a.price, "is_veg": a.is_veg, "is_egg": a.is_egg, "is_available": a.is_available, "category": a.category}}

@app.post("/add-ons/{add_on_id}/delete")
async def delete_add_on(add_on_id: int, db: Session = Depends(get_db)):
    a = db.query(AddOn).filter(AddOn.id == add_on_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Add-on not found")
    db.query(item_add_ons).filter(item_add_ons.c.add_on_id == add_on_id).delete()
    db.delete(a)
    db.commit()
    return {"message": "Add-on deleted"}

@app.get("/combos/{restaurant_id}")
async def get_combos(restaurant_id: int, db: Session = Depends(get_db)):
    cached = cache_get(f"combos:{restaurant_id}")
    if cached: return json.loads(cached)
    rows = db.query(Combo).filter(Combo.restaurant_id == restaurant_id).all()
    result = []
    for c in rows:
        items = db.query(ComboItem).filter(ComboItem.combo_id == c.id).all()
        menu_items = []
        for ci in items:
            mi = db.query(MenuItem).filter(MenuItem.id == ci.item_id).first()
            if mi:
                menu_items.append({"id": mi.id, "name": mi.name, "price": mi.price, "quantity": ci.quantity})
        result.append({
            "id": c.id, "restaurant_id": c.restaurant_id, "name": c.name,
            "price": c.price, "original_price": c.original_price,
            "is_available": c.is_available, "image": c.image,
            "items": menu_items
        })
    data = {"combos": result}
    cache_set(f"combos:{restaurant_id}", json.dumps(data), CACHE_TTL)
    return data

@app.post("/combos")
async def create_combo(payload: ComboPayload, db: Session = Depends(get_db)):
    c = Combo(restaurant_id=payload.restaurant_id, name=payload.name, price=payload.price,
              original_price=payload.original_price, is_available=payload.is_available, image=payload.image)
    db.add(c)
    db.commit()
    db.refresh(c)
    for item_id in payload.item_ids:
        db.add(ComboItem(combo_id=c.id, item_id=item_id, quantity=1))
    db.commit()
    cache_delete(f"combos:{payload.restaurant_id}")
    return {"combo": {"id": c.id, "restaurant_id": c.restaurant_id, "name": c.name,
                      "price": c.price, "original_price": c.original_price,
                      "is_available": c.is_available, "image": c.image}}

@app.post("/combos/{combo_id}")
async def update_combo(combo_id: int, payload: ComboPayload, db: Session = Depends(get_db)):
    c = db.query(Combo).filter(Combo.id == combo_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Combo not found")
    c.name = payload.name
    c.price = payload.price
    c.original_price = payload.original_price
    c.is_available = payload.is_available
    c.image = payload.image
    rid = c.restaurant_id
    db.commit()
    db.query(ComboItem).filter(ComboItem.combo_id == combo_id).delete()
    for item_id in payload.item_ids:
        db.add(ComboItem(combo_id=combo_id, item_id=item_id, quantity=1))
    db.commit()
    db.refresh(c)
    cache_delete(f"combos:{rid}")
    return {"combo": {"id": c.id, "restaurant_id": c.restaurant_id, "name": c.name,
                      "price": c.price, "original_price": c.original_price,
                      "is_available": c.is_available, "image": c.image}}

@app.post("/combos/{combo_id}/delete")
async def delete_combo(combo_id: int, db: Session = Depends(get_db)):
    c = db.query(Combo).filter(Combo.id == combo_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Combo not found")
    rid = c.restaurant_id
    db.query(ComboItem).filter(ComboItem.combo_id == combo_id).delete()
    db.delete(c)
    db.commit()
    cache_delete(f"combos:{rid}")
    return {"message": "Combo deleted"}

@app.get("/menu/{item_id}/add-ons")
async def get_item_add_ons(item_id: int, db: Session = Depends(get_db)):
    rows = db.query(item_add_ons).filter(item_add_ons.c.item_id == item_id).all()
    add_on_ids = [r.add_on_id for r in rows]
    add_ons = db.query(AddOn).filter(AddOn.id.in_(add_on_ids)).all() if add_on_ids else []
    return {"add_ons": [{"id": a.id, "name": a.name, "price": a.price, "is_veg": a.is_veg, "is_egg": a.is_egg} for a in add_ons]}

@app.post("/menu/{item_id}/add-ons")
async def set_item_add_ons(item_id: int, payload: ItemAddOnsPayload, db: Session = Depends(get_db)):
    db.query(item_add_ons).filter(item_add_ons.c.item_id == item_id).delete()
    for aid in payload.add_on_ids:
        db.execute(item_add_ons.insert().values(item_id=item_id, add_on_id=aid))
    db.commit()
    return {"message": "Add-ons updated"}

@app.get("/restaurants/{restaurant_id}")
async def get_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    r = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return {"restaurant": {"id": r.id, "name": r.name, "description": r.description, "image": r.image, "delivery_time": r.delivery_time, "latitude": r.latitude, "longitude": r.longitude, "restaurant_type": r.restaurant_type, "address": r.address, "is_open": r.is_open if r.is_open is not None else True, "open_time": r.open_time, "close_time": r.close_time, "available_days": r.available_days, "packing_charge": r.packing_charge or 0, "tax_percent": r.tax_percent or 0, "tax_type": r.tax_type or 'forward'}}

@app.post("/restaurants/{restaurant_id}/update")
async def update_restaurant(restaurant_id: int, payload: RestaurantUpdatePayload, db: Session = Depends(get_db)):
    r = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    updates = {k: v for k, v in payload.dict().items() if v is not None}
    for key, value in updates.items():
        setattr(r, key, value)
    db.commit()
    db.refresh(r)
    cache_delete("restaurants:all")
    return {"restaurant": {"id": r.id, "name": r.name, "description": r.description, "image": r.image, "delivery_time": r.delivery_time, "latitude": r.latitude, "longitude": r.longitude, "restaurant_type": r.restaurant_type, "address": r.address, "is_open": r.is_open if r.is_open is not None else True, "open_time": r.open_time, "close_time": r.close_time, "available_days": r.available_days, "packing_charge": r.packing_charge or 0, "tax_percent": r.tax_percent or 0, "tax_type": r.tax_type or 'forward'}}

@app.get("/spend-save/{restaurant_id}")
async def get_spend_saves(restaurant_id: int, db: Session = Depends(get_db)):
    rows = db.query(SpendSaveRule).filter(SpendSaveRule.restaurant_id == restaurant_id).all()
    return {"spend_saves": [{"id": r.id, "restaurant_id": r.restaurant_id, "name": r.name, "rule_type": r.rule_type, "min_cart_value": r.min_cart_value, "target_cart_value": r.target_cart_value, "reward_type": r.reward_type, "reward_value": r.reward_value, "discount_scope": r.discount_scope, "discount_scope_value": r.discount_scope_value, "reward_item_name": r.reward_item_name or '', "message": r.message or '', "is_active": r.is_active, "valid_from": r.valid_from.isoformat() if r.valid_from else None, "valid_until": r.valid_until.isoformat() if r.valid_until else None, "time_from": r.time_from, "time_until": r.time_until, "created_at": r.created_at.isoformat() if r.created_at else None} for r in rows]}

@app.post("/spend-save")
async def create_spend_save(payload: SpendSavePayload, db: Session = Depends(get_db)):
    rule = SpendSaveRule(
        restaurant_id=payload.restaurant_id,
        name=payload.name,
        rule_type=payload.rule_type,
        min_cart_value=payload.min_cart_value,
        target_cart_value=payload.target_cart_value,
        reward_type=payload.reward_type,
        reward_value=payload.reward_value,
        discount_scope=payload.discount_scope,
        discount_scope_value=payload.discount_scope_value,
        reward_item_name=payload.reward_item_name,
        message=payload.message,
        is_active=payload.is_active,
        valid_from=datetime.fromisoformat(payload.valid_from) if payload.valid_from else None,
        valid_until=datetime.fromisoformat(payload.valid_until) if payload.valid_until else None,
        time_from=payload.time_from, time_until=payload.time_until,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"spend_save": {"id": rule.id, "restaurant_id": rule.restaurant_id, "name": rule.name, "rule_type": rule.rule_type, "min_cart_value": rule.min_cart_value, "target_cart_value": rule.target_cart_value, "reward_type": rule.reward_type, "reward_value": rule.reward_value, "discount_scope": rule.discount_scope, "discount_scope_value": rule.discount_scope_value, "reward_item_name": rule.reward_item_name or '', "message": rule.message or '', "is_active": rule.is_active, "valid_from": rule.valid_from.isoformat() if rule.valid_from else None, "valid_until": rule.valid_until.isoformat() if rule.valid_until else None, "time_from": rule.time_from, "time_until": rule.time_until}}

@app.post("/spend-save/{rule_id}")
async def update_spend_save(rule_id: int, payload: SpendSavePayload, db: Session = Depends(get_db)):
    rule = db.query(SpendSaveRule).filter(SpendSaveRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Spend & Save rule not found")
    rule.name = payload.name
    rule.rule_type = payload.rule_type
    rule.min_cart_value = payload.min_cart_value
    rule.target_cart_value = payload.target_cart_value
    rule.reward_type = payload.reward_type
    rule.reward_value = payload.reward_value
    rule.discount_scope = payload.discount_scope
    rule.discount_scope_value = payload.discount_scope_value
    rule.reward_item_name = payload.reward_item_name
    rule.message = payload.message
    rule.is_active = payload.is_active
    rule.valid_from = datetime.fromisoformat(payload.valid_from) if payload.valid_from else None
    rule.valid_until = datetime.fromisoformat(payload.valid_until) if payload.valid_until else None
    rule.time_from = payload.time_from; rule.time_until = payload.time_until
    db.commit()
    db.refresh(rule)
    return {"spend_save": {"id": rule.id, "restaurant_id": rule.restaurant_id, "name": rule.name, "rule_type": rule.rule_type, "min_cart_value": rule.min_cart_value, "target_cart_value": rule.target_cart_value, "reward_type": rule.reward_type, "reward_value": rule.reward_value, "discount_scope": rule.discount_scope, "discount_scope_value": rule.discount_scope_value, "reward_item_name": rule.reward_item_name or '', "message": rule.message or '', "is_active": rule.is_active, "valid_from": rule.valid_from.isoformat() if rule.valid_from else None, "valid_until": rule.valid_until.isoformat() if rule.valid_until else None, "time_from": rule.time_from, "time_until": rule.time_until}}

class SpendSaveTogglePayload(BaseModel):
    is_active: bool

@app.post("/spend-save/{rule_id}/toggle")
async def toggle_spend_save(rule_id: int, payload: SpendSaveTogglePayload, db: Session = Depends(get_db)):
    rule = db.query(SpendSaveRule).filter(SpendSaveRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Spend & Save rule not found")
    rule.is_active = payload.is_active
    db.commit()
    db.refresh(rule)
    return {"spend_save": {"id": rule.id, "is_active": rule.is_active}}

@app.post("/spend-save/{rule_id}/delete")
async def delete_spend_save(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(SpendSaveRule).filter(SpendSaveRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Spend & Save rule not found")
    db.delete(rule)
    db.commit()
    return {"message": "Upsell rule deleted"}

@app.get("/bulk-discounts/{restaurant_id}")
async def get_bulk_discounts(restaurant_id: int, db: Session = Depends(get_db)):
    rows = db.query(BulkDiscount).filter(BulkDiscount.restaurant_id == restaurant_id).all()
    return {"bulk_discounts": [{"id": r.id, "restaurant_id": r.restaurant_id, "name": r.name, "scope": r.scope, "scope_value": r.scope_value, "discount_type": r.discount_type, "discount_value": r.discount_value, "is_active": r.is_active, "valid_from": r.valid_from.isoformat() if r.valid_from else None, "valid_until": r.valid_until.isoformat() if r.valid_until else None, "time_from": r.time_from, "time_until": r.time_until, "created_at": r.created_at.isoformat() if r.created_at else None} for r in rows]}

@app.post("/bulk-discounts")
async def create_bulk_discount(payload: BulkDiscountPayload, db: Session = Depends(get_db)):
    d = BulkDiscount(
        restaurant_id=payload.restaurant_id, name=payload.name, scope=payload.scope,
        scope_value=payload.scope_value, discount_type=payload.discount_type,
        discount_value=payload.discount_value, is_active=payload.is_active,
        valid_from=datetime.fromisoformat(payload.valid_from) if payload.valid_from else None,
        valid_until=datetime.fromisoformat(payload.valid_until) if payload.valid_until else None,
        time_from=payload.time_from, time_until=payload.time_until,
    )
    db.add(d); db.commit(); db.refresh(d)
    return {"bulk_discount": {"id": d.id, "restaurant_id": d.restaurant_id, "name": d.name, "scope": d.scope, "scope_value": d.scope_value, "discount_type": d.discount_type, "discount_value": d.discount_value, "is_active": d.is_active, "valid_from": d.valid_from.isoformat() if d.valid_from else None, "valid_until": d.valid_until.isoformat() if d.valid_until else None, "time_from": d.time_from, "time_until": d.time_until}}

@app.post("/bulk-discounts/{discount_id}")
async def update_bulk_discount(discount_id: int, payload: BulkDiscountPayload, db: Session = Depends(get_db)):
    d = db.query(BulkDiscount).filter(BulkDiscount.id == discount_id).first()
    if not d: raise HTTPException(status_code=404, detail="Bulk discount not found")
    d.name = payload.name; d.scope = payload.scope; d.scope_value = payload.scope_value
    d.discount_type = payload.discount_type; d.discount_value = payload.discount_value; d.is_active = payload.is_active
    d.valid_from = datetime.fromisoformat(payload.valid_from) if payload.valid_from else None
    d.valid_until = datetime.fromisoformat(payload.valid_until) if payload.valid_until else None
    d.time_from = payload.time_from; d.time_until = payload.time_until
    db.commit(); db.refresh(d)
    return {"bulk_discount": {"id": d.id, "restaurant_id": d.restaurant_id, "name": d.name, "scope": d.scope, "scope_value": d.scope_value, "discount_type": d.discount_type, "discount_value": d.discount_value, "is_active": d.is_active, "valid_from": d.valid_from.isoformat() if d.valid_from else None, "valid_until": d.valid_until.isoformat() if d.valid_until else None, "time_from": d.time_from, "time_until": d.time_until}}

class BulkDiscountTogglePayload(BaseModel):
    is_active: bool

@app.post("/bulk-discounts/{discount_id}/toggle")
async def toggle_bulk_discount(discount_id: int, payload: BulkDiscountTogglePayload, db: Session = Depends(get_db)):
    d = db.query(BulkDiscount).filter(BulkDiscount.id == discount_id).first()
    if not d: raise HTTPException(status_code=404, detail="Bulk discount not found")
    d.is_active = payload.is_active; db.commit(); db.refresh(d)
    return {"bulk_discount": {"id": d.id, "is_active": d.is_active}}

@app.post("/bulk-discounts/{discount_id}/delete")
async def delete_bulk_discount(discount_id: int, db: Session = Depends(get_db)):
    d = db.query(BulkDiscount).filter(BulkDiscount.id == discount_id).first()
    if not d: raise HTTPException(status_code=404, detail="Bulk discount not found")
    db.delete(d); db.commit()
    return {"message": "Bulk discount deleted"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
