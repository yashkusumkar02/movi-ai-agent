from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db import get_db, Stop
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/stops", tags=["stops"])

class StopCreate(BaseModel):
    name: str
    latitude: float
    longitude: float

class StopResponse(BaseModel):
    stop_id: int
    name: str
    latitude: float
    longitude: float
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[StopResponse])
def get_stops(db: Session = Depends(get_db)):
    return db.query(Stop).all()

@router.get("/{stop_id}", response_model=StopResponse)
def get_stop(stop_id: int, db: Session = Depends(get_db)):
    stop = db.query(Stop).filter(Stop.stop_id == stop_id).first()
    if not stop:
        raise HTTPException(status_code=404, detail="Stop not found")
    return stop

@router.post("/", response_model=StopResponse)
def create_stop(stop: StopCreate, db: Session = Depends(get_db)):
    db_stop = Stop(**stop.dict())
    db.add(db_stop)
    db.commit()
    db.refresh(db_stop)
    return db_stop

@router.put("/{stop_id}", response_model=StopResponse)
def update_stop(stop_id: int, stop: StopCreate, db: Session = Depends(get_db)):
    db_stop = db.query(Stop).filter(Stop.stop_id == stop_id).first()
    if not db_stop:
        raise HTTPException(status_code=404, detail="Stop not found")
    
    for key, value in stop.dict().items():
        setattr(db_stop, key, value)
    
    db.commit()
    db.refresh(db_stop)
    return db_stop

@router.delete("/{stop_id}")
def delete_stop(stop_id: int, db: Session = Depends(get_db)):
    db_stop = db.query(Stop).filter(Stop.stop_id == stop_id).first()
    if not db_stop:
        raise HTTPException(status_code=404, detail="Stop not found")
    
    db.delete(db_stop)
    db.commit()
    return {"message": "Stop deleted successfully"}
