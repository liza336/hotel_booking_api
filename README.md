# Hotel Booking API

A REST API for managing hotel rooms and bookings, built with FastAPI and SQLite.

## Features
- Register and log in (JWT tokens)
- Admins manage rooms; guests browse and book
- Double-booking protection
- Search available rooms by date and capacity
- Automatic total price calculation

## Setup (Windows)
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```
Then open `.env` and set `SECRET_KEY` to a long random string.

## Run
```powershell
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## Test
```powershell
python -m pytest
```

## Notes
The first account registered becomes the admin.