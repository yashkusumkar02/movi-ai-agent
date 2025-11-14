from fastapi import FastAPI, Depends, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import time
from db import get_db, init_db, Stop, Path, PathStop, Route, DailyTrip, Deployment, Vehicle, Driver
from agent.graph import agent_graph
from agent.state import AgentState
from agent.vision import process_screenshot

# Import routers
from routers import stops, paths, routes, vehicles, drivers, trips, deployments

app = FastAPI(title="Movi API")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(stops.router)
app.include_router(paths.router)
app.include_router(routes.router)
app.include_router(vehicles.router)
app.include_router(drivers.router)
app.include_router(trips.router)
app.include_router(deployments.router)

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

# Ops Endpoints
@app.get("/ops/unassigned_vehicles_count")
def get_unassigned_vehicles_count(db: Session = Depends(get_db)):
    """Get count of vehicles not assigned to any trip"""
    assigned_vehicle_ids = db.query(Deployment.vehicle_id).distinct().all()
    assigned_ids = [v[0] for v in assigned_vehicle_ids]
    
    total_vehicles = db.query(Vehicle).count()
    unassigned_count = total_vehicles - len(assigned_ids)
    
    return {"unassigned_vehicles_count": unassigned_count}

@app.get("/ops/free_vehicles")
def get_free_vehicles(db: Session = Depends(get_db)):
    """Get all vehicles not currently assigned to any trip"""
    assigned_vehicle_ids = db.query(Deployment.vehicle_id).distinct().all()
    assigned_ids = [v[0] for v in assigned_vehicle_ids]
    
    free_vehicles = db.query(Vehicle).filter(~Vehicle.vehicle_id.in_(assigned_ids)).all()
    
    return [
        {
            "vehicle_id": v.vehicle_id,
            "license_plate": v.license_plate,
            "type": v.type.value,
            "capacity": v.capacity
        }
        for v in free_vehicles
    ]

@app.get("/ops/trip_status/{trip_id}")
def get_trip_status(trip_id: int, db: Session = Depends(get_db)):
    """Get status of a specific trip"""
    trip = db.query(DailyTrip).filter(DailyTrip.trip_id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    deployment = db.query(Deployment).filter(Deployment.trip_id == trip_id).first()
    
    return {
        "trip_id": trip.trip_id,
        "display_name": trip.display_name,
        "booking_status_percentage": trip.booking_status_percentage,
        "live_status": trip.live_status,
        "has_deployment": deployment is not None,
        "vehicle_id": deployment.vehicle_id if deployment else None,
        "driver_id": deployment.driver_id if deployment else None
    }

@app.get("/ops/routes_using_path/{path_id}")
def get_routes_using_path(path_id: int, db: Session = Depends(get_db)):
    """Get all routes that use a specific path"""
    path = db.query(Path).filter(Path.path_id == path_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="Path not found")
    
    routes = db.query(Route).filter(Route.path_id == path_id).all()
    
    return {
        "path_id": path_id,
        "path_name": path.path_name,
        "routes": [
            {
                "route_id": r.route_id,
                "route_display_name": r.route_display_name,
                "shift_time": r.shift_time,
                "direction": r.direction,
                "status": r.status.value
            }
            for r in routes
        ]
    }

class CreateStopRequest(BaseModel):
    name: str
    latitude: float
    longitude: float

@app.post("/ops/create_stop")
def create_stop_ops(stop: CreateStopRequest, db: Session = Depends(get_db)):
    """Create a new stop"""
    db_stop = Stop(**stop.dict())
    db.add(db_stop)
    db.commit()
    db.refresh(db_stop)
    return {"stop_id": db_stop.stop_id, "name": db_stop.name}

class CreatePathRequest(BaseModel):
    name: str
    stop_ids: List[int]

@app.post("/ops/create_path")
def create_path_ops(request: CreatePathRequest, db: Session = Depends(get_db)):
    """Create a new path with ordered stops"""
    # Create path
    path = Path(path_name=request.name)
    db.add(path)
    db.commit()
    db.refresh(path)
    
    # Add path stops
    for seq, stop_id in enumerate(request.stop_ids, start=1):
        # Verify stop exists
        stop = db.query(Stop).filter(Stop.stop_id == stop_id).first()
        if not stop:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"Stop {stop_id} not found")
        
        path_stop = PathStop(path_id=path.path_id, stop_id=stop_id, seq=seq)
        db.add(path_stop)
    
    db.commit()
    return {"path_id": path.path_id, "path_name": path.path_name}

class CreateRouteFromPathRequest(BaseModel):
    path_id: int
    shift_time: str
    direction: str
    start_point: str
    end_point: str

@app.post("/ops/create_route_from_path")
def create_route_from_path_ops(request: CreateRouteFromPathRequest, db: Session = Depends(get_db)):
    """Create a route from an existing path"""
    # Verify path exists
    path = db.query(Path).filter(Path.path_id == request.path_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="Path not found")
    
    route_display_name = f"{request.start_point} - {request.end_point} ({request.shift_time})"
    
    route = Route(
        path_id=request.path_id,
        route_display_name=route_display_name,
        shift_time=request.shift_time,
        direction=request.direction,
        start_point=request.start_point,
        end_point=request.end_point,
        status="active"
    )
    
    db.add(route)
    db.commit()
    db.refresh(route)
    
    return {"route_id": route.route_id, "route_display_name": route.route_display_name}

class AssignRequest(BaseModel):
    trip_id: int
    vehicle_id: int
    driver_id: int

@app.post("/ops/assign")
def assign_vehicle_driver(request: AssignRequest, db: Session = Depends(get_db)):
    """Assign vehicle and driver to a trip"""
    # Verify trip exists
    trip = db.query(DailyTrip).filter(DailyTrip.trip_id == request.trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    # Verify vehicle exists
    vehicle = db.query(Vehicle).filter(Vehicle.vehicle_id == request.vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    
    # Verify driver exists
    driver = db.query(Driver).filter(Driver.driver_id == request.driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    # Check if deployment already exists
    existing = db.query(Deployment).filter(Deployment.trip_id == request.trip_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Trip already has a deployment")
    
    deployment = Deployment(
        trip_id=request.trip_id,
        vehicle_id=request.vehicle_id,
        driver_id=request.driver_id
    )
    
    db.add(deployment)
    db.commit()
    db.refresh(deployment)
    
    return {"deployment_id": deployment.deployment_id, "message": "Assignment successful"}

class RemoveVehicleRequest(BaseModel):
    trip_id: int

@app.post("/ops/remove_vehicle")
def remove_vehicle_from_trip(request: RemoveVehicleRequest, db: Session = Depends(get_db)):
    """Remove vehicle assignment from a trip"""
    deployment = db.query(Deployment).filter(Deployment.trip_id == request.trip_id).first()
    if not deployment:
        raise HTTPException(status_code=404, detail="No deployment found for this trip")
    
    db.delete(deployment)
    db.commit()
    
    return {"message": "Vehicle removed successfully"}

class DeleteTripRequest(BaseModel):
    trip_id: int

@app.post("/ops/delete_trip")
def delete_trip_ops(request: DeleteTripRequest, db: Session = Depends(get_db)):
    """Delete a trip (and its deployment if exists)"""
    trip = db.query(DailyTrip).filter(DailyTrip.trip_id == request.trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    # Delete deployment first if exists
    deployment = db.query(Deployment).filter(Deployment.trip_id == request.trip_id).first()
    if deployment:
        db.delete(deployment)
    
    db.delete(trip)
    db.commit()
    
    return {"message": "Trip deleted successfully"}

# Agent Endpoints
class ChatRequest(BaseModel):
    text: str
    currentPage: str
    selectedRowContext: Optional[Dict[str, Any]] = None
    sessionId: Optional[str] = None  # Add session tracking

class ChatResponse(BaseModel):
    reply: str
    sessionId: Optional[str] = None  # Return session ID for continuation

# Simple in-memory session store for confirmation workflows
session_store: Dict[str, AgentState] = {}

@app.post("/agent/chat", response_model=ChatResponse)
def agent_chat(request: ChatRequest):
    """Agent chat endpoint using LangGraph"""
    session_id = request.sessionId or str(hash(time.time()))
    
    # Check if we have a pending confirmation state
    if request.sessionId and request.sessionId in session_store:
        # Continue existing conversation
        existing_state = session_store[request.sessionId]
        existing_state["user_text"] = request.text
        
        # Run graph with existing state
        result = agent_graph.invoke(existing_state)
        
        # Clean up session if confirmation is complete
        if not result.get("awaiting_confirmation"):
            session_store.pop(request.sessionId, None)
        
        return ChatResponse(
            reply=result.get("final_response", "No response generated."),
            sessionId=request.sessionId if result.get("awaiting_confirmation") else None
        )
    
    # Initialize new state
    current_page_value = request.currentPage if request.currentPage in ["busDashboard", "manageRoute"] else "busDashboard"
    
    initial_state: AgentState = {
        "current_page": current_page_value,  # type: ignore
        "user_text": request.text,
        "selected_ids": request.selectedRowContext or {},
        "intent": "",
        "entities": {},
        "consequence_notes": None,
        "awaiting_confirmation": False,
        "confirmation_received": None,
        "action_result": None,
        "final_response": None
    }
    
    # Run the graph
    result = agent_graph.invoke(initial_state)
    
    # If awaiting confirmation, store state for continuation
    if result.get("awaiting_confirmation"):
        session_store[session_id] = result  # type: ignore
        return ChatResponse(
            reply=result.get("final_response", "I'm sorry, I couldn't process that request."),
            sessionId=session_id
        )
    
    # Return the final response
    return ChatResponse(
        reply=result.get("final_response", "I'm sorry, I couldn't process that request."),
        sessionId=None
    )

class VisionResponse(BaseModel):
    reply: str
    sessionId: Optional[str] = None  # Add session tracking for confirmations

@app.post("/agent/vision", response_model=VisionResponse)
async def agent_vision(file: UploadFile = File(...)):
    """Agent vision endpoint - OCR screenshot and process as remove vehicle command"""
    try:
        # Read uploaded image
        image_bytes = await file.read()
        
        # Process screenshot with OCR
        ocr_result = process_screenshot(image_bytes)
        
        if not ocr_result["success"]:
            return VisionResponse(
                reply=f"Could not process image: {ocr_result.get('error', 'Unknown error')}"
            )
        
        # Extract trip info
        trip_id = ocr_result["trip_id"]
        display_name = ocr_result["display_name"]
        confidence = ocr_result["confidence"]
        
        # Create state as if user said "remove vehicle from <trip>"
        initial_state: AgentState = {
            "current_page": "busDashboard",  # type: ignore
            "user_text": f"remove vehicle from {display_name}",
            "selected_ids": {},
            "intent": "remove_vehicle",
            "entities": {"trip_id": trip_id},
            "consequence_notes": None,
            "awaiting_confirmation": False,
            "confirmation_received": None,
            "action_result": None,
            "final_response": None
        }
        
        # Run through the graph (will go through check_consequences)
        result = agent_graph.invoke(initial_state)
        
        # Generate session ID if awaiting confirmation
        response_session_id = None
        if result.get("awaiting_confirmation"):
            response_session_id = str(hash(time.time()))
            session_store[response_session_id] = result  # type: ignore
        
        # Prepend OCR info to response
        ocr_info = f"📸 Detected trip: '{display_name}' (confidence: {confidence:.0%}). "
        final_reply = ocr_info + result.get("final_response", "Action completed.")
        
        return VisionResponse(reply=final_reply, sessionId=response_session_id)
    
    except Exception as e:
        return VisionResponse(reply=f"Error processing screenshot: {str(e)}")

@app.get("/")
def root():
    return {"message": "Movi API is running"}
