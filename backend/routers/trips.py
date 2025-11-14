from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db import get_db, DailyTrip
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/trips", tags=["trips"])

class TripCreate(BaseModel):
    route_id: int
    display_name: str
    booking_status_percentage: int
    live_status: str

class TripResponse(BaseModel):
    trip_id: int
    route_id: int
    display_name: str
    booking_status_percentage: int
    live_status: str
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[TripResponse])
def get_trips(db: Session = Depends(get_db)):
    return db.query(DailyTrip).all()

@router.get("/{trip_id}", response_model=TripResponse)
def get_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.query(DailyTrip).filter(DailyTrip.trip_id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip

@router.post("/", response_model=TripResponse)
def create_trip(trip: TripCreate, db: Session = Depends(get_db)):
    db_trip = DailyTrip(**trip.dict())
    db.add(db_trip)
    db.commit()
    db.refresh(db_trip)
    return db_trip

@router.put("/{trip_id}", response_model=TripResponse)
def update_trip(trip_id: int, trip: TripCreate, db: Session = Depends(get_db)):
    db_trip = db.query(DailyTrip).filter(DailyTrip.trip_id == trip_id).first()
    if not db_trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    for key, value in trip.dict().items():
        setattr(db_trip, key, value)
    
    db.commit()
    db.refresh(db_trip)
    return db_trip

@router.delete("/{trip_id}")
def delete_trip(trip_id: int, db: Session = Depends(get_db)):
    db_trip = db.query(DailyTrip).filter(DailyTrip.trip_id == trip_id).first()
    if not db_trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    db.delete(db_trip)
    db.commit()
    return {"message": "Trip deleted successfully"}
