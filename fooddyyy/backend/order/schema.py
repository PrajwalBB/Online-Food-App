from pydantic import BaseModel
from typing import Optional

class CreateOrderRequest(BaseModel):
    user_id: str
    promo_code: Optional[str] = None
    restaurant_name: Optional[str] = None
    restaurant_note: str = ""
    delivery_address: str = ""
    delivery_instructions: str = ""
    contact_phone: str = ""
