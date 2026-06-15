from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import os, json, uvicorn

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///profile.db")
if DATABASE_URL.startswith("postgresql"):
    engine = create_engine(DATABASE_URL, pool_size=10, max_overflow=20, pool_pre_ping=True)
else:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

app = FastAPI(title="Profile Service")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Profile(Base):
    __tablename__ = "profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True)
    name = Column(String, default="")
    mobile = Column(String, default="")
    email = Column(String, default="")
    dob = Column(String, default="")
    gender = Column(String, default="")
    addresses = Column(Text, default="[]")
    favorites = Column(Text, default="[]")
    payments = Column(Text, default="[]")
    preferences = Column(Text, default="{}")

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class ProfileUpdate(BaseModel):
    user_id: str
    name: str = ""
    mobile: str = ""
    email: str = ""
    dob: str = ""
    gender: str = ""
    addresses: str = "[]"
    favorites: str = "[]"
    payments: str = "[]"
    preferences: str = "{}"
    new_user_id: str | None = None

    @field_validator("mobile")
    @classmethod
    def validate_mobile(cls, v):
        if v and (not v.isdigit() or len(v) != 10):
            raise ValueError("Mobile number must be exactly 10 digits")
        return v

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, v):
        if v and v not in ("", "male", "female", "other"):
            raise ValueError("Gender must be male, female, or other")
        return v

@app.get("/profile/{user_id}")
async def get_profile(user_id: str, db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    if not profile:
        return {"user_id": user_id, "name": "", "mobile": "", "email": "", "dob": "", "gender": "",
                "addresses": "[]", "favorites": "[]", "payments": "[]", "preferences": "{}"}
    return {
        "user_id": profile.user_id, "name": profile.name, "mobile": profile.mobile,
        "email": profile.email, "dob": profile.dob, "gender": profile.gender,
        "addresses": profile.addresses, "favorites": profile.favorites,
        "payments": profile.payments, "preferences": profile.preferences
    }

@app.post("/profile/update")
async def update_profile(req: ProfileUpdate, db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == req.user_id).first()
    if profile:
        if req.new_user_id and req.new_user_id != req.user_id:
            existing = db.query(Profile).filter(Profile.user_id == req.new_user_id).first()
            if existing:
                raise HTTPException(status_code=400, detail="User ID already taken")
            profile.user_id = req.new_user_id
        profile.name = req.name
        profile.mobile = req.mobile
        profile.email = req.email
        profile.dob = req.dob
        profile.gender = req.gender
        profile.addresses = req.addresses
        profile.favorites = req.favorites
        profile.payments = req.payments
        profile.preferences = req.preferences
    else:
        uid = req.new_user_id or req.user_id
        profile = Profile(user_id=uid, name=req.name, mobile=req.mobile, email=req.email,
                          dob=req.dob, gender=req.gender, addresses=req.addresses,
                          favorites=req.favorites, payments=req.payments, preferences=req.preferences)
        db.add(profile)
    db.commit()
    db.refresh(profile)
    return {"message": "Profile saved", "profile": {
        "user_id": profile.user_id, "name": profile.name, "mobile": profile.mobile,
        "email": profile.email, "dob": profile.dob, "gender": profile.gender,
        "addresses": profile.addresses, "favorites": profile.favorites,
        "payments": profile.payments, "preferences": profile.preferences
    }}

@app.post("/profile/delete")
async def delete_profile(req: dict, db: Session = Depends(get_db)):
    user_id = req.get("user_id")
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    if profile:
        db.delete(profile)
        db.commit()
    return {"message": "Profile deleted"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8005)
