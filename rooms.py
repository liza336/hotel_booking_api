from app.auth import require_admin
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/rooms", tags=["Rooms"])


# CREATE a room
@router.post("/", response_model=schemas.RoomOut, status_code=201)
def create_room(room: schemas.RoomCreate, db: Session = Depends(get_db), admin=Depends(require_admin)):
    existing = db.query(models.Room).filter(models.Room.room_number == room.room_number).first()
    if existing:
        raise HTTPException(status_code=400, detail="Room number already exists")

    new_room = models.Room(**room.model_dump())
    db.add(new_room)
    db.commit()
    db.refresh(new_room)
    return new_room


# LIST all rooms
@router.get("/", response_model=List[schemas.RoomOut])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(models.Room).all()

# SEARCH rooms that are free for a date range
@router.get("/available", response_model=List[schemas.RoomOut])
def available_rooms(
    check_in: date,
    check_out: date,
    guests: int = Query(1, gt=0),
    db: Session = Depends(get_db),
):
    if check_out <= check_in:
        raise HTTPException(status_code=400, detail="Check-out must be after check-in")

    # Rooms that have a confirmed booking overlapping these dates
    booked_room_ids = (
        db.query(models.Booking.room_id)
        .filter(
            models.Booking.status == "confirmed",
            models.Booking.check_in < check_out,
            models.Booking.check_out > check_in,
        )
        .subquery()
    )

    # Active rooms that are big enough and not in the booked list
    return (
        db.query(models.Room)
        .filter(
            models.Room.is_active == True,
            models.Room.capacity >= guests,
            models.Room.id.not_in(booked_room_ids),
        )
        .all()
    )
# GET one room by id
@router.get("/{room_id}", response_model=schemas.RoomOut)
def get_room(room_id: int, db: Session = Depends(get_db)):
    room = db.query(models.Room).filter(models.Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


# UPDATE a room
@router.put("/{room_id}", response_model=schemas.RoomOut)
def update_room(room_id: int, updates: schemas.RoomUpdate, db: Session = Depends(get_db), admin=Depends(require_admin)):
    room = db.query(models.Room).filter(models.Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(room, field, value)

    db.commit()
    db.refresh(room)
    return room


# DELETE a room
@router.delete("/{room_id}", status_code=204)
def delete_room(room_id: int, db: Session = Depends(get_db), admin=Depends(require_admin)):
    room = db.query(models.Room).filter(models.Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    db.delete(room)
    db.commit()