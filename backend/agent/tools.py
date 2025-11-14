from sqlalchemy.orm import Session
from db import SessionLocal, Stop, Path, PathStop, Route, DailyTrip, Deployment, Vehicle, Driver
from typing import Dict, List, Any, Optional

def get_db_session() -> Session:
    """Get a database session"""
    return SessionLocal()

def count_unassigned_vehicles() -> Dict[str, Any]:
    """Count vehicles not assigned to any trip"""
    db = get_db_session()
    try:
        assigned_vehicle_ids = db.query(Deployment.vehicle_id).distinct().all()
        assigned_ids = [v[0] for v in assigned_vehicle_ids]
        
        total_vehicles = db.query(Vehicle).count()
        unassigned_count = total_vehicles - len(assigned_ids)
        
        return {
            "success": True,
            "unassigned_count": unassigned_count,
            "total_vehicles": total_vehicles
        }
    finally:
        db.close()

def get_trip_status(trip_id: int) -> Dict[str, Any]:
    """Get status of a specific trip"""
    db = get_db_session()
    try:
        trip = db.query(DailyTrip).filter(DailyTrip.trip_id == trip_id).first()
        if not trip:
            return {"success": False, "error": "Trip not found"}
        
        deployment = db.query(Deployment).filter(Deployment.trip_id == trip_id).first()
        
        return {
            "success": True,
            "trip_id": trip.trip_id,
            "display_name": trip.display_name,
            "booking_status_percentage": trip.booking_status_percentage,
            "live_status": trip.live_status,
            "has_deployment": deployment is not None,
            "vehicle_id": deployment.vehicle_id if deployment else None,
            "driver_id": deployment.driver_id if deployment else None
        }
    finally:
        db.close()

def list_stops_for_path(path_id: int) -> Dict[str, Any]:
    """List ordered stops for a path"""
    db = get_db_session()
    try:
        path = db.query(Path).filter(Path.path_id == path_id).first()
        if not path:
            return {"success": False, "error": "Path not found"}
        
        path_stops = db.query(PathStop, Stop).join(Stop).filter(
            PathStop.path_id == path_id
        ).order_by(PathStop.seq).all()
        
        stops = [
            {
                "stop_id": stop.stop_id,
                "name": stop.name,
                "latitude": stop.latitude,
                "longitude": stop.longitude,
                "seq": ps.seq
            }
            for ps, stop in path_stops
        ]
        
        return {
            "success": True,
            "path_id": path_id,
            "path_name": path.path_name,
            "stops": stops
        }
    finally:
        db.close()

def list_routes_using_path(path_id: int) -> Dict[str, Any]:
    """Get all routes that use a specific path"""
    db = get_db_session()
    try:
        path = db.query(Path).filter(Path.path_id == path_id).first()
        if not path:
            return {"success": False, "error": "Path not found"}
        
        routes = db.query(Route).filter(Route.path_id == path_id).all()
        
        return {
            "success": True,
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
    finally:
        db.close()

def create_stop(name: str, latitude: float, longitude: float) -> Dict[str, Any]:
    """Create a new stop"""
    db = get_db_session()
    try:
        db_stop = Stop(name=name, latitude=latitude, longitude=longitude)
        db.add(db_stop)
        db.commit()
        db.refresh(db_stop)
        
        return {
            "success": True,
            "stop_id": db_stop.stop_id,
            "name": db_stop.name
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()

def create_path(name: str, stop_ids: List[int]) -> Dict[str, Any]:
    """Create a new path with ordered stops"""
    db = get_db_session()
    try:
        # Create path
        path = Path(path_name=name)
        db.add(path)
        db.commit()
        db.refresh(path)
        
        # Add path stops
        for seq, stop_id in enumerate(stop_ids, start=1):
            stop = db.query(Stop).filter(Stop.stop_id == stop_id).first()
            if not stop:
                db.rollback()
                return {"success": False, "error": f"Stop {stop_id} not found"}
            
            path_stop = PathStop(path_id=path.path_id, stop_id=stop_id, seq=seq)
            db.add(path_stop)
        
        db.commit()
        return {
            "success": True,
            "path_id": path.path_id,
            "path_name": path.path_name
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()

def create_route_from_path(
    path_id: int,
    shift_time: str,
    direction: str,
    start_point: str,
    end_point: str
) -> Dict[str, Any]:
    """Create a route from an existing path"""
    db = get_db_session()
    try:
        # Verify path exists
        path = db.query(Path).filter(Path.path_id == path_id).first()
        if not path:
            return {"success": False, "error": "Path not found"}
        
        route_display_name = f"{start_point} - {end_point} ({shift_time})"
        
        route = Route(
            path_id=path_id,
            route_display_name=route_display_name,
            shift_time=shift_time,
            direction=direction,
            start_point=start_point,
            end_point=end_point,
            status="active"
        )
        
        db.add(route)
        db.commit()
        db.refresh(route)
        
        return {
            "success": True,
            "route_id": route.route_id,
            "route_display_name": route.route_display_name
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()

def assign_vehicle_and_driver(
    trip_id: int,
    vehicle_id: int,
    driver_id: int
) -> Dict[str, Any]:
    """Assign vehicle and driver to a trip"""
    db = get_db_session()
    try:
        # Verify trip exists
        trip = db.query(DailyTrip).filter(DailyTrip.trip_id == trip_id).first()
        if not trip:
            return {"success": False, "error": "Trip not found"}
        
        # Verify vehicle exists
        vehicle = db.query(Vehicle).filter(Vehicle.vehicle_id == vehicle_id).first()
        if not vehicle:
            return {"success": False, "error": "Vehicle not found"}
        
        # Verify driver exists
        driver = db.query(Driver).filter(Driver.driver_id == driver_id).first()
        if not driver:
            return {"success": False, "error": "Driver not found"}
        
        # Check if deployment already exists
        existing = db.query(Deployment).filter(Deployment.trip_id == trip_id).first()
        if existing:
            return {"success": False, "error": "Trip already has a deployment"}
        
        deployment = Deployment(
            trip_id=trip_id,
            vehicle_id=vehicle_id,
            driver_id=driver_id
        )
        
        db.add(deployment)
        db.commit()
        db.refresh(deployment)
        
        return {
            "success": True,
            "deployment_id": deployment.deployment_id,
            "message": "Assignment successful"
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()

def remove_vehicle_from_trip(trip_id: int) -> Dict[str, Any]:
    """Remove vehicle assignment from a trip"""
    db = get_db_session()
    try:
        deployment = db.query(Deployment).filter(Deployment.trip_id == trip_id).first()
        if not deployment:
            return {"success": False, "error": "No deployment found for this trip"}
        
        db.delete(deployment)
        db.commit()
        
        return {
            "success": True,
            "message": "Vehicle removed successfully"
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()

def delete_trip(trip_id: int) -> Dict[str, Any]:
    """Delete a trip (and its deployment if exists)"""
    db = get_db_session()
    try:
        trip = db.query(DailyTrip).filter(DailyTrip.trip_id == trip_id).first()
        if not trip:
            return {"success": False, "error": "Trip not found"}
        
        # Delete deployment first if exists
        deployment = db.query(Deployment).filter(Deployment.trip_id == trip_id).first()
        if deployment:
            db.delete(deployment)
        
        db.delete(trip)
        db.commit()
        
        return {
            "success": True,
            "message": "Trip deleted successfully"
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()
