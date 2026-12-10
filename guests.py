from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import require_admin

router = APIRouter(prefix="/guests", tags=["Guests"])


# LIST all guests (admin only)
@router.get("/", response_model=List[schemas.GuestOut])
def list_guests(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return db.query(models.Guest).all()