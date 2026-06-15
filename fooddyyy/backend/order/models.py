from sqlalchemy import Column, Integer, String, Text, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    items = Column(Text)  # JSON string
    status = Column(String, default="pending")
    total_price = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    restaurant_note = Column(Text, default="")
    delivery_address = Column(Text, default="")
    delivery_instructions = Column(String, default="")
    contact_phone = Column(String, default="")
