from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db import get_db, Deployment
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/deployments", tags=["deployments"])

class DeploymentCreate(BaseModel):
    trip_id: int
    vehicle_id: int
    driver_id: int

class DeploymentResponse(BaseModel):
    deployment_id: int
    trip_id: int
    vehicle_id: int
    driver_id: int
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[DeploymentResponse])
def get_deployments(db: Session = Depends(get_db)):
    return db.query(Deployment).all()

@router.get("/{deployment_id}", response_model=DeploymentResponse)
def get_deployment(deployment_id: int, db: Session = Depends(get_db)):
    deployment = db.query(Deployment).filter(Deployment.deployment_id == deployment_id).first()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return deployment

@router.post("/", response_model=DeploymentResponse)
def create_deployment(deployment: DeploymentCreate, db: Session = Depends(get_db)):
    db_deployment = Deployment(**deployment.dict())
    db.add(db_deployment)
    db.commit()
    db.refresh(db_deployment)
    return db_deployment

@router.put("/{deployment_id}", response_model=DeploymentResponse)
def update_deployment(deployment_id: int, deployment: DeploymentCreate, db: Session = Depends(get_db)):
    db_deployment = db.query(Deployment).filter(Deployment.deployment_id == deployment_id).first()
    if not db_deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    for key, value in deployment.dict().items():
        setattr(db_deployment, key, value)
    
    db.commit()
    db.refresh(db_deployment)
    return db_deployment

@router.delete("/{deployment_id}")
def delete_deployment(deployment_id: int, db: Session = Depends(get_db)):
    db_deployment = db.query(Deployment).filter(Deployment.deployment_id == deployment_id).first()
    if not db_deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    db.delete(db_deployment)
    db.commit()
    return {"message": "Deployment deleted successfully"}
