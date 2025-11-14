// Data models
export interface Stop {
  stop_id: number;
  name: string;
  latitude: number;
  longitude: number;
}

export interface Path {
  path_id: number;
  path_name: string;
}

export interface Route {
  route_id: number;
  path_id: number;
  route_display_name: string;
  shift_time: string;
  direction: string;
  start_point: string;
  end_point: string;
  status: string;
}

export interface Vehicle {
  vehicle_id: number;
  license_plate: string;
  type: string;
  capacity: number;
}

export interface Driver {
  driver_id: number;
  name: string;
  phone_number: string;
}

export interface DailyTrip {
  trip_id: number;
  route_id: number;
  display_name: string;
  booking_status_percentage: number;
  live_status: string;
}

export interface Deployment {
  deployment_id: number;
  trip_id: number;
  vehicle_id: number;
  driver_id: number;
}

export interface ChatMessage {
  text: string;
  currentPage: string;
  selectedRowContext?: Record<string, unknown>;
  sessionId?: string; // For confirmation workflows
}

export interface ChatResponse {
  reply: string;
  sessionId?: string | null; // Returned if awaiting confirmation
}

// API client
const API_BASE_URL = 'http://localhost:8000';

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  // Generic GET method
  private async get<T>(endpoint: string): Promise<T> {
    const response = await fetch(`${this.baseUrl}${endpoint}`);
    if (!response.ok) {
      throw new Error(`GET ${endpoint} failed: ${response.statusText}`);
    }
    return response.json();
  }

  // Generic POST method
  private async post<T>(endpoint: string, data: unknown): Promise<T> {
    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(data),
    });
    if (!response.ok) {
      throw new Error(`POST ${endpoint} failed: ${response.statusText}`);
    }
    return response.json();
  }

  // Stops
  async getStops(): Promise<Stop[]> {
    return this.get<Stop[]>('/stops/');
  }

  // Paths
  async getPaths(): Promise<Path[]> {
    return this.get<Path[]>('/paths/');
  }

  async getPathStops(pathId: number): Promise<Stop[]> {
    return this.get<Stop[]>(`/paths/${pathId}/stops`);
  }

  // Routes
  async getRoutes(): Promise<Route[]> {
    return this.get<Route[]>('/routes/');
  }

  // Vehicles
  async getVehicles(): Promise<Vehicle[]> {
    return this.get<Vehicle[]>('/vehicles/');
  }

  // Drivers
  async getDrivers(): Promise<Driver[]> {
    return this.get<Driver[]>('/drivers/');
  }

  // Trips
  async getTrips(): Promise<DailyTrip[]> {
    return this.get<DailyTrip[]>('/trips/');
  }

  // Deployments
  async getDeployments(): Promise<Deployment[]> {
    return this.get<Deployment[]>('/deployments/');
  }

  // Ops endpoints
  async getUnassignedVehiclesCount(): Promise<{ unassigned_vehicles_count: number }> {
    return this.get('/ops/unassigned_vehicles_count');
  }

  async getFreeVehicles(): Promise<Vehicle[]> {
    return this.get('/ops/free_vehicles');
  }

  async getTripStatus(tripId: number): Promise<{
    trip_id: number;
    display_name: string;
    booking_status_percentage: number;
    live_status: string;
    has_deployment: boolean;
    vehicle_id: number | null;
    driver_id: number | null;
  }> {
    return this.get(`/ops/trip_status/${tripId}`);
  }

  async getRoutesUsingPath(pathId: number): Promise<{
    path_id: number;
    path_name: string;
    routes: Array<{
      route_id: number;
      route_display_name: string;
      shift_time: string;
      direction: string;
      status: string;
    }>;
  }> {
    return this.get(`/ops/routes_using_path/${pathId}`);
  }

  async createStop(stop: { name: string; latitude: number; longitude: number }): Promise<{ stop_id: number; name: string }> {
    return this.post('/ops/create_stop', stop);
  }

  async createPath(path: { name: string; stop_ids: number[] }): Promise<{ path_id: number; path_name: string }> {
    return this.post('/ops/create_path', path);
  }

  async createRouteFromPath(route: {
    path_id: number;
    shift_time: string;
    direction: string;
    start_point: string;
    end_point: string;
  }): Promise<{ route_id: number; route_display_name: string }> {
    return this.post('/ops/create_route_from_path', route);
  }

  async assignVehicleDriver(assignment: {
    trip_id: number;
    vehicle_id: number;
    driver_id: number;
  }): Promise<{ deployment_id: number; message: string }> {
    return this.post('/ops/assign', assignment);
  }

  async removeVehicle(tripId: number): Promise<{ message: string }> {
    return this.post('/ops/remove_vehicle', { trip_id: tripId });
  }

  async deleteTrip(tripId: number): Promise<{ message: string }> {
    return this.post('/ops/delete_trip', { trip_id: tripId });
  }

  // Agent endpoints
  async sendChatMessage(message: ChatMessage): Promise<ChatResponse> {
    return this.post<ChatResponse>('/agent/chat', message);
  }
}

export const apiClient = new ApiClient(API_BASE_URL);
