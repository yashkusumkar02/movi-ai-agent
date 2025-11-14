-- Stops Table
CREATE TABLE stops (
    stop_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL
);

-- Paths Table
CREATE TABLE paths (
    path_id INTEGER PRIMARY KEY,
    path_name TEXT NOT NULL
);

-- PathStops Table
CREATE TABLE path_stops (
    id INTEGER PRIMARY KEY,
    path_id INTEGER NOT NULL,
    stop_id INTEGER NOT NULL,
    seq INTEGER NOT NULL,
    FOREIGN KEY (path_id) REFERENCES paths(path_id),
    FOREIGN KEY (stop_id) REFERENCES stops(stop_id)
);

-- Routes Table
CREATE TABLE routes (
    route_id INTEGER PRIMARY KEY,
    path_id INTEGER NOT NULL,
    route_display_name TEXT NOT NULL,
    shift_time TEXT NOT NULL,
    direction TEXT NOT NULL,
    start_point TEXT NOT NULL,
    end_point TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('active', 'deactivated')),
    FOREIGN KEY (path_id) REFERENCES paths(path_id)
);

-- Vehicles Table
CREATE TABLE vehicles (
    vehicle_id INTEGER PRIMARY KEY,
    license_plate TEXT UNIQUE NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('Bus', 'Cab')),
    capacity INTEGER NOT NULL
);

-- Drivers Table
CREATE TABLE drivers (
    driver_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    phone_number TEXT NOT NULL
);

-- DailyTrips Table
CREATE TABLE daily_trips (
    trip_id INTEGER PRIMARY KEY,
    route_id INTEGER NOT NULL,
    display_name TEXT NOT NULL,
    booking_status_percentage INTEGER NOT NULL,
    live_status TEXT NOT NULL,
    FOREIGN KEY (route_id) REFERENCES routes(route_id)
);

-- Deployments Table
CREATE TABLE deployments (
    deployment_id INTEGER PRIMARY KEY,
    trip_id INTEGER NOT NULL UNIQUE,
    vehicle_id INTEGER NOT NULL,
    driver_id INTEGER NOT NULL,
    FOREIGN KEY (trip_id) REFERENCES daily_trips(trip_id),
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id),
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id)
);
