from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import enum

SQLALCHEMY_DATABASE_URL = "sqlite:///./movi.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class VehicleType(str, enum.Enum):
    BUS = "Bus"
    CAB = "Cab"

class RouteStatus(str, enum.Enum):
    ACTIVE = "active"
    DEACTIVATED = "deactivated"

class Stop(Base):
    __tablename__ = "stops"
    
    stop_id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

class Path(Base):
    __tablename__ = "paths"
    
    path_id = Column(Integer, primary_key=True, index=True)
    path_name = Column(String, nullable=False)
    
    path_stops = relationship("PathStop", back_populates="path", cascade="all, delete-orphan")
    routes = relationship("Route", back_populates="path")

class PathStop(Base):
    __tablename__ = "path_stops"
    
    id = Column(Integer, primary_key=True, index=True)
    path_id = Column(Integer, ForeignKey("paths.path_id"), nullable=False)
    stop_id = Column(Integer, ForeignKey("stops.stop_id"), nullable=False)
    seq = Column(Integer, nullable=False)
    
    path = relationship("Path", back_populates="path_stops")
    stop = relationship("Stop")

class Route(Base):
    __tablename__ = "routes"
    
    route_id = Column(Integer, primary_key=True, index=True)
    path_id = Column(Integer, ForeignKey("paths.path_id"), nullable=False)
    route_display_name = Column(String, nullable=False)
    shift_time = Column(String, nullable=False)
    direction = Column(String, nullable=False)
    start_point = Column(String, nullable=False)
    end_point = Column(String, nullable=False)
    status = Column(Enum(RouteStatus), default=RouteStatus.ACTIVE, nullable=False)
    
    path = relationship("Path", back_populates="routes")
    daily_trips = relationship("DailyTrip", back_populates="route")

class Vehicle(Base):
    __tablename__ = "vehicles"
    
    vehicle_id = Column(Integer, primary_key=True, index=True)
    license_plate = Column(String, unique=True, nullable=False)
    type = Column(Enum(VehicleType), nullable=False)
    capacity = Column(Integer, nullable=False)
    
    deployments = relationship("Deployment", back_populates="vehicle")

class Driver(Base):
    __tablename__ = "drivers"
    
    driver_id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone_number = Column(String, nullable=False)
    
    deployments = relationship("Deployment", back_populates="driver")

class DailyTrip(Base):
    __tablename__ = "daily_trips"
    
    trip_id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.route_id"), nullable=False)
    display_name = Column(String, nullable=False)
    booking_status_percentage = Column(Integer, nullable=False)
    live_status = Column(String, nullable=False)
    
    route = relationship("Route", back_populates="daily_trips")
    deployment = relationship("Deployment", back_populates="trip", uselist=False)

class Deployment(Base):
    __tablename__ = "deployments"
    
    deployment_id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("daily_trips.trip_id"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("drivers.driver_id"), nullable=False)
    
    __table_args__ = (UniqueConstraint('trip_id', name='uq_trip_id'),)
    
    trip = relationship("DailyTrip", back_populates="deployment")
    vehicle = relationship("Vehicle", back_populates="deployments")
    driver = relationship("Driver", back_populates="deployments")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)
