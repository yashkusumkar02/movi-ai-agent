from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db import get_db, Route, RouteStatus
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/routes", tags=["routes"])

class RouteCreate(BaseModel):
    path_id: int
    route_display_name: str
    shift_time: str
    direction: str
    start_point: str
    end_point: str
    status: str = "active"

class RouteResponse(BaseModel):
    route_id: int
    path_id: int
    route_display_name: str
    shift_time: str
    direction: str
    start_point: str
    end_point: str
    status: str
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[RouteResponse])
def get_routes(db: Session = Depends(get_db)):
    return db.query(Route).all()

@router.get("/{route_id}", response_model=RouteResponse)
def get_route(route_id: int, db: Session = Depends(get_db)):
    route = db.query(Route).filter(Route.route_id == route_id).first()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    return route

@router.post("/", response_model=RouteResponse)
def create_route(route: RouteCreate, db: Session = Depends(get_db)):
    db_route = Route(**route.dict())
    db.add(db_route)
    db.commit()
    db.refresh(db_route)
    return db_route

@router.put("/{route_id}", response_model=RouteResponse)
def update_route(route_id: int, route: RouteCreate, db: Session = Depends(get_db)):
    db_route = db.query(Route).filter(Route.route_id == route_id).first()
    if not db_route:
        raise HTTPException(status_code=404, detail="Route not found")
    
    for key, value in route.dict().items():
        setattr(db_route, key, value)
    
    db.commit()
    db.refresh(db_route)
    return db_route

@router.delete("/{route_id}")
def delete_route(route_id: int, db: Session = Depends(get_db)):
    db_route = db.query(Route).filter(Route.route_id == route_id).first()
    if not db_route:
        raise HTTPException(status_code=404, detail="Route not found")
    
    db.delete(db_route)
    db.commit()
    return {"message": "Route deleted successfully"}
