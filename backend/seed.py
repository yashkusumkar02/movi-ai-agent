from db import SessionLocal, init_db, Stop, Path, PathStop, Route, Vehicle, Driver, DailyTrip, Deployment
from db import VehicleType, RouteStatus

def seed_data():
    init_db()
    db = SessionLocal()
    
    # Clear existing data
    db.query(Deployment).delete()
    db.query(DailyTrip).delete()
    db.query(Route).delete()
    db.query(PathStop).delete()
    db.query(Path).delete()
    db.query(Stop).delete()
    db.query(Vehicle).delete()
    db.query(Driver).delete()
    db.commit()
    
    # Seed Stops
    stops_data = [
        {"name": "Gavipuram", "latitude": 12.9352, "longitude": 77.5844},
        {"name": "Temple Circle", "latitude": 12.9716, "longitude": 77.5946},
        {"name": "Peenya", "latitude": 13.0297, "longitude": 77.5200},
        {"name": "Electronic City", "latitude": 12.8456, "longitude": 77.6603},
        {"name": "Whitefield", "latitude": 12.9698, "longitude": 77.7499},
        {"name": "Koramangala", "latitude": 12.9279, "longitude": 77.6271},
        {"name": "Indiranagar", "latitude": 12.9784, "longitude": 77.6408},
        {"name": "Jayanagar", "latitude": 12.9250, "longitude": 77.5838},
        {"name": "Malleshwaram", "latitude": 13.0059, "longitude": 77.5738},
        {"name": "BTM Layout", "latitude": 12.9165, "longitude": 77.6101}
    ]
    
    stops = []
    for stop_data in stops_data:
        stop = Stop(**stop_data)
        db.add(stop)
        stops.append(stop)
    db.commit()
    
    # Refresh to get IDs
    for stop in stops:
        db.refresh(stop)
    
    # Seed Paths
    paths_data = [
        {"path_name": "North-South Route", "stop_ids": [1, 2, 6, 8, 4]},
        {"path_name": "East-West Route", "stop_ids": [3, 9, 2, 7, 5]},
        {"path_name": "Central Loop", "stop_ids": [6, 7, 10, 8, 1]}
    ]
    
    paths = []
    for path_data in paths_data:
        path = Path(path_name=path_data["path_name"])
        db.add(path)
        db.commit()
        db.refresh(path)
        
        for seq, stop_id in enumerate(path_data["stop_ids"], start=1):
            path_stop = PathStop(path_id=path.path_id, stop_id=stop_id, seq=seq)
            db.add(path_stop)
        
        paths.append(path)
    db.commit()
    
    # Seed Routes
    routes_data = [
        {"path_id": 1, "shift_time": "06:00", "direction": "Forward", "start_point": "Gavipuram", "end_point": "Electronic City"},
        {"path_id": 1, "shift_time": "06:00", "direction": "Reverse", "start_point": "Electronic City", "end_point": "Gavipuram"},
        {"path_id": 1, "shift_time": "09:00", "direction": "Forward", "start_point": "Gavipuram", "end_point": "Electronic City"},
        {"path_id": 1, "shift_time": "09:00", "direction": "Reverse", "start_point": "Electronic City", "end_point": "Gavipuram"},
        {"path_id": 2, "shift_time": "07:00", "direction": "Forward", "start_point": "Peenya", "end_point": "Whitefield"},
        {"path_id": 2, "shift_time": "07:00", "direction": "Reverse", "start_point": "Whitefield", "end_point": "Peenya"},
        {"path_id": 2, "shift_time": "10:00", "direction": "Forward", "start_point": "Peenya", "end_point": "Whitefield"},
        {"path_id": 2, "shift_time": "10:00", "direction": "Reverse", "start_point": "Whitefield", "end_point": "Peenya"},
        {"path_id": 3, "shift_time": "08:00", "direction": "Forward", "start_point": "Koramangala", "end_point": "Gavipuram"},
        {"path_id": 3, "shift_time": "08:00", "direction": "Reverse", "start_point": "Gavipuram", "end_point": "Koramangala"},
        {"path_id": 3, "shift_time": "11:00", "direction": "Forward", "start_point": "Koramangala", "end_point": "Gavipuram"},
        {"path_id": 3, "shift_time": "11:00", "direction": "Reverse", "start_point": "Gavipuram", "end_point": "Koramangala"}
    ]
    
    routes = []
    for route_data in routes_data:
        route_display_name = f"{route_data['start_point']} - {route_data['end_point']} ({route_data['shift_time']})"
        route = Route(
            path_id=route_data["path_id"],
            route_display_name=route_display_name,
            shift_time=route_data["shift_time"],
            direction=route_data["direction"],
            start_point=route_data["start_point"],
            end_point=route_data["end_point"],
            status=RouteStatus.ACTIVE
        )
        db.add(route)
        routes.append(route)
    db.commit()
    
    for route in routes:
        db.refresh(route)
    
    # Seed Vehicles
    vehicles_data = [
        {"license_plate": "KA01AB1234", "type": VehicleType.BUS, "capacity": 45},
        {"license_plate": "KA02CD5678", "type": VehicleType.BUS, "capacity": 40},
        {"license_plate": "KA03EF9012", "type": VehicleType.BUS, "capacity": 45},
        {"license_plate": "KA04GH3456", "type": VehicleType.BUS, "capacity": 35},
        {"license_plate": "KA05IJ7890", "type": VehicleType.CAB, "capacity": 4},
        {"license_plate": "KA06KL1234", "type": VehicleType.CAB, "capacity": 6},
        {"license_plate": "KA07MN5678", "type": VehicleType.CAB, "capacity": 4},
        {"license_plate": "KA08OP9012", "type": VehicleType.BUS, "capacity": 42},
        {"license_plate": "KA09QR3456", "type": VehicleType.BUS, "capacity": 38},
        {"license_plate": "KA10ST7890", "type": VehicleType.CAB, "capacity": 7}
    ]
    
    vehicles = []
    for vehicle_data in vehicles_data:
        vehicle = Vehicle(**vehicle_data)
        db.add(vehicle)
        vehicles.append(vehicle)
    db.commit()
    
    for vehicle in vehicles:
        db.refresh(vehicle)
    
    # Seed Drivers
    drivers_data = [
        {"name": "Rajesh Kumar", "phone_number": "+91-9876543210"},
        {"name": "Suresh Patel", "phone_number": "+91-9876543211"},
        {"name": "Mahesh Sharma", "phone_number": "+91-9876543212"},
        {"name": "Ramesh Rao", "phone_number": "+91-9876543213"},
        {"name": "Ganesh Iyer", "phone_number": "+91-9876543214"},
        {"name": "Prakash Nair", "phone_number": "+91-9876543215"},
        {"name": "Venkatesh Reddy", "phone_number": "+91-9876543216"},
        {"name": "Santosh Singh", "phone_number": "+91-9876543217"},
        {"name": "Anil Desai", "phone_number": "+91-9876543218"},
        {"name": "Vijay Mehta", "phone_number": "+91-9876543219"}
    ]
    
    drivers = []
    for driver_data in drivers_data:
        driver = Driver(**driver_data)
        db.add(driver)
        drivers.append(driver)
    db.commit()
    
    for driver in drivers:
        db.refresh(driver)
    
    # Seed DailyTrips
    trips_data = [
        {"route_id": 1, "display_name": "Bulk - 00:01", "booking_status_percentage": 25, "live_status": "SCHEDULED"},
        {"route_id": 2, "display_name": "Morning Return - 06:30", "booking_status_percentage": 60, "live_status": "SCHEDULED"},
        {"route_id": 3, "display_name": "Mid Morning - 09:15", "booking_status_percentage": 45, "live_status": "IN_PROGRESS"},
        {"route_id": 4, "display_name": "Mid Morning Return - 09:45", "booking_status_percentage": 50, "live_status": "SCHEDULED"},
        {"route_id": 5, "display_name": "East-West Morning - 07:00", "booking_status_percentage": 70, "live_status": "COMPLETED"},
        {"route_id": 6, "display_name": "East-West Return - 07:30", "booking_status_percentage": 65, "live_status": "IN_PROGRESS"},
        {"route_id": 7, "display_name": "East-West Mid - 10:00", "booking_status_percentage": 30, "live_status": "SCHEDULED"},
        {"route_id": 8, "display_name": "East-West Mid Return - 10:30", "booking_status_percentage": 35, "live_status": "SCHEDULED"},
        {"route_id": 9, "display_name": "Loop Morning - 08:00", "booking_status_percentage": 80, "live_status": "COMPLETED"},
        {"route_id": 10, "display_name": "Loop Return - 08:30", "booking_status_percentage": 75, "live_status": "IN_PROGRESS"},
        {"route_id": 11, "display_name": "Loop Late - 11:00", "booking_status_percentage": 20, "live_status": "SCHEDULED"},
        {"route_id": 12, "display_name": "Loop Late Return - 11:30", "booking_status_percentage": 15, "live_status": "SCHEDULED"}
    ]
    
    trips = []
    for trip_data in trips_data:
        trip = DailyTrip(**trip_data)
        db.add(trip)
        trips.append(trip)
    db.commit()
    
    for trip in trips:
        db.refresh(trip)
    
    # Seed Deployments (only some trips get deployments)
    deployments_data = [
        {"trip_id": 3, "vehicle_id": 1, "driver_id": 1},
        {"trip_id": 5, "vehicle_id": 2, "driver_id": 2},
        {"trip_id": 6, "vehicle_id": 3, "driver_id": 3},
        {"trip_id": 9, "vehicle_id": 4, "driver_id": 4},
        {"trip_id": 10, "vehicle_id": 5, "driver_id": 5}
    ]
    
    for deployment_data in deployments_data:
        deployment = Deployment(**deployment_data)
        db.add(deployment)
    db.commit()
    
    print("✅ Database seeded successfully!")
    print(f"   - {len(stops)} stops")
    print(f"   - {len(paths)} paths")
    print(f"   - {len(routes)} routes")
    print(f"   - {len(vehicles)} vehicles")
    print(f"   - {len(drivers)} drivers")
    print(f"   - {len(trips)} daily trips")
    print(f"   - {len(deployments_data)} deployments")
    
    db.close()

if __name__ == "__main__":
    seed_data()
