from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db import get_db, Path, PathStop
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/paths", tags=["paths"])

class PathCreate(BaseModel):
    path_name: str

class PathResponse(BaseModel):
    path_id: int
    path_name: str
    
    class Config:
        from_attributes = True

class StopInPath(BaseModel):
    stop_id: int
    name: str
    latitude: float
    longitude: float
    seq: int
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[PathResponse])
def get_paths(db: Session = Depends(get_db)):
    return db.query(Path).all()

@router.get("/{path_id}", response_model=PathResponse)
def get_path(path_id: int, db: Session = Depends(get_db)):
    path = db.query(Path).filter(Path.path_id == path_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="Path not found")
    return path

@router.get("/{path_id}/stops", response_model=List[StopInPath])
def get_path_stops(path_id: int, db: Session = Depends(get_db)):
    path = db.query(Path).filter(Path.path_id == path_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="Path not found")
    
    path_stops = db.query(PathStop).filter(PathStop.path_id == path_id).order_by(PathStop.seq).all()
    
    result = []
    for ps in path_stops:
        result.append({
            "stop_id": ps.stop.stop_id,
            "name": ps.stop.name,
            "latitude": ps.stop.latitude,
            "longitude": ps.stop.longitude,
            "seq": ps.seq
        })
    
    return result

@router.post("/", response_model=PathResponse)
def create_path(path: PathCreate, db: Session = Depends(get_db)):
    db_path = Path(**path.dict())
    db.add(db_path)
    db.commit()
    db.refresh(db_path)
    return db_path

@router.put("/{path_id}", response_model=PathResponse)
def update_path(path_id: int, path: PathCreate, db: Session = Depends(get_db)):
    db_path = db.query(Path).filter(Path.path_id == path_id).first()
    if not db_path:
        raise HTTPException(status_code=404, detail="Path not found")
    
    for key, value in path.dict().items():
        setattr(db_path, key, value)
    
    db.commit()
    db.refresh(db_path)
    return db_path

@router.delete("/{path_id}")
def delete_path(path_id: int, db: Session = Depends(get_db)):
    db_path = db.query(Path).filter(Path.path_id == path_id).first()
    if not db_path:
        raise HTTPException(status_code=404, detail="Path not found")
    
    db.delete(db_path)
    db.commit()
    return {"message": "Path deleted successfully"}
