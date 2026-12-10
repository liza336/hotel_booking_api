from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.auth import hash_password, verify_password, create_token

router = APIRouter(prefix="/auth", tags=["Auth"])


# REGISTER a new account
@router.post("/register", response_model=schemas.GuestOut, status_code=201)
def register(data: schemas.GuestCreate, db: Session = Depends(get_db)):
    if db.query(models.Guest).filter(models.Guest.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Learning shortcut: the very first account becomes the admin
    is_first = db.query(models.Guest).count() == 0

    user = models.Guest(
        full_name=data.full_name,
        email=data.email,
        phone=data.phone,
        hashed_password=hash_password(data.password),
        role="admin" if is_first else "guest",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# LOGIN: send email (as "username") and password, get a token back
@router.post("/login", response_model=schemas.Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.Guest).filter(models.Guest.email == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Wrong email or password")

    return {"access_token": create_token(user.id), "token_type": "bearer"}