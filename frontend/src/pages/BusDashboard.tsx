import { useEffect, useState } from 'react';
import { apiClient, DailyTrip, Vehicle, Driver } from '../api/client';
import MoviChat from '../components/MoviChat';

interface AssignModalState {
  isOpen: boolean;
  tripId: number | null;
  tripName: string;
}

export default function BusDashboard() {
  const [trips, setTrips] = useState<DailyTrip[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [assignModal, setAssignModal] = useState<AssignModalState>({
    isOpen: false,
    tripId: null,
    tripName: '',
  });
  const [freeVehicles, setFreeVehicles] = useState<Vehicle[]>([]);
  const [drivers, setDrivers] = useState<Driver[]>([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState<string>('');
  const [selectedDriverId, setSelectedDriverId] = useState<string>('');
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    loadTrips();
  }, []);

  const loadTrips = async () => {
    try {
      setLoading(true);
      const data = await apiClient.getTrips();
      setTrips(data);
      setError(null);
    } catch (err) {
      setError('Failed to load trips');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const openAssignModal = async (tripId: number, tripName: string) => {
    setAssignModal({ isOpen: true, tripId, tripName });
    setSelectedVehicleId('');
    setSelectedDriverId('');
    
    try {
      const [vehicles, allDrivers] = await Promise.all([
        apiClient.getFreeVehicles(),
        apiClient.getDrivers(),
      ]);
      setFreeVehicles(vehicles);
      setDrivers(allDrivers);
    } catch (err) {
      console.error('Failed to load vehicles/drivers:', err);
    }
  };

  const closeAssignModal = () => {
    setAssignModal({ isOpen: false, tripId: null, tripName: '' });
    setSelectedVehicleId('');
    setSelectedDriverId('');
  };

  const handleAssign = async () => {
    if (!assignModal.tripId || !selectedVehicleId || !selectedDriverId) return;

    try {
      setActionLoading(true);
      await apiClient.assignVehicleDriver({
        trip_id: assignModal.tripId,
        vehicle_id: parseInt(selectedVehicleId),
        driver_id: parseInt(selectedDriverId),
      });
      closeAssignModal();
      await loadTrips(); // Reload trips
    } catch (err) {
      console.error('Failed to assign:', err);
      alert('Failed to assign vehicle and driver');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRemoveVehicle = async (tripId: number) => {
    if (!confirm('Remove vehicle assignment from this trip?')) return;

    try {
      setActionLoading(true);
      await apiClient.removeVehicle(tripId);
      await loadTrips(); // Reload trips
    } catch (err) {
      console.error('Failed to remove vehicle:', err);
      alert('Failed to remove vehicle');
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-6">Bus Dashboard - Daily Trips</h1>

        {loading && (
          <div className="text-center py-8">
            <p className="text-gray-600">Loading trips...</p>
          </div>
        )}

        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4">
            {error}
          </div>
        )}

        {!loading && !error && (
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-100">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Trip ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Display Name
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Route ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Booking %
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Live Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {trips.map((trip) => (
                  <tr key={trip.trip_id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      {trip.trip_id}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {trip.display_name}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {trip.route_id}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {trip.booking_status_percentage}%
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span
                        className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                          trip.live_status === 'COMPLETED'
                            ? 'bg-green-100 text-green-800'
                            : trip.live_status === 'IN_PROGRESS'
                            ? 'bg-yellow-100 text-yellow-800'
                            : 'bg-blue-100 text-blue-800'
                        }`}
                      >
                        {trip.live_status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium space-x-2">
                      <button
                        onClick={() => openAssignModal(trip.trip_id, trip.display_name)}
                        className="text-blue-600 hover:text-blue-900"
                        disabled={actionLoading}
                      >
                        Assign
                      </button>
                      <button
                        onClick={() => handleRemoveVehicle(trip.trip_id)}
                        className="text-red-600 hover:text-red-900"
                        disabled={actionLoading}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!loading && !error && trips.length === 0 && (
          <div className="text-center py-8">
            <p className="text-gray-600">No trips found</p>
          </div>
        )}
      </div>

      {/* Assign Modal */}
      {assignModal.isOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Assign Vehicle & Driver</h2>
            <p className="text-sm text-gray-600 mb-4">Trip: {assignModal.tripName}</p>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Vehicle (Free Only)
                </label>
                <select
                  value={selectedVehicleId}
                  onChange={(e) => setSelectedVehicleId(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:border-blue-500"
                >
                  <option value="">Select a vehicle...</option>
                  {freeVehicles.map((vehicle) => (
                    <option key={vehicle.vehicle_id} value={vehicle.vehicle_id}>
                      {vehicle.license_plate} - {vehicle.type} (Capacity: {vehicle.capacity})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Driver
                </label>
                <select
                  value={selectedDriverId}
                  onChange={(e) => setSelectedDriverId(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:border-blue-500"
                >
                  <option value="">Select a driver...</option>
                  {drivers.map((driver) => (
                    <option key={driver.driver_id} value={driver.driver_id}>
                      {driver.name} - {driver.phone_number}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex gap-3 mt-6">
              <button
                onClick={handleAssign}
                disabled={!selectedVehicleId || !selectedDriverId || actionLoading}
                className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 disabled:bg-gray-400 transition"
              >
                {actionLoading ? 'Assigning...' : 'Assign'}
              </button>
              <button
                onClick={closeAssignModal}
                disabled={actionLoading}
                className="flex-1 bg-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-400 transition"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      <MoviChat currentPage="BusDashboard" />
    </div>
  );
}
