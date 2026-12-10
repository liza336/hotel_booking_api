from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user

router = APIRouter(prefix="/bookings", tags=["Bookings"])


# Finds a booking and makes sure the user is allowed to touch it
def get_allowed_booking(booking_id: int, db: Session, user: models.Guest):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking or (user.role != "admin" and booking.guest_id != user.id):
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking


# CREATE a booking for the logged-in user
@router.post("/", response_model=schemas.BookingOut, status_code=201)
def create_booking(
    booking: schemas.BookingCreate,
    db: Session = Depends(get_db),
    user: models.Guest = Depends(get_current_user),
):
    if booking.check_out <= booking.check_in:
        raise HTTPException(status_code=400, detail="Check-out must be after check-in")
    if booking.check_in < date.today():
        raise HTTPException(status_code=400, detail="Check-in cannot be in the past")

    room = db.query(models.Room).filter(models.Room.id == booking.room_id).first()
    if not room or not room.is_active:
        raise HTTPException(status_code=404, detail="Room not found or not available")

    overlap = (
        db.query(models.Booking)
        .filter(
            models.Booking.room_id == booking.room_id,
            models.Booking.status == "confirmed",
            models.Booking.check_in < booking.check_out,
            models.Booking.check_out > booking.check_in,
        )
        .first()
    )
    if overlap:
        raise HTTPException(status_code=409, detail="Room is already booked for these dates")

    nights = (booking.check_out - booking.check_in).days
    total_price = nights * room.price_per_night

    new_booking = models.Booking(
        room_id=booking.room_id,
        guest_id=user.id,
        check_in=booking.check_in,
        check_out=booking.check_out,
        total_price=total_price,
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return new_booking


# LIST bookings: admins see all, guests see only their own
@router.get("/", response_model=List[schemas.BookingOut])
def list_bookings(db: Session = Depends(get_db), user: models.Guest = Depends(get_current_user)):
    query = db.query(models.Booking)
    if user.role != "admin":
        query = query.filter(models.Booking.guest_id == user.id)
    return query.all()


# GET one booking
@router.get("/{booking_id}", response_model=schemas.BookingOut)
def get_booking(booking_id: int, db: Session = Depends(get_db), user: models.Guest = Depends(get_current_user)):
    return get_allowed_booking(booking_id, db, user)


# CANCEL a booking
@router.patch("/{booking_id}/cancel", response_model=schemas.BookingOut)
def cancel_booking(booking_id: int, db: Session = Depends(get_db), user: models.Guest = Depends(get_current_user)):
    booking = get_allowed_booking(booking_id, db, user)
    if booking.status == "cancelled":
        raise HTTPException(status_code=400, detail="Booking is already cancelled")

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return booking