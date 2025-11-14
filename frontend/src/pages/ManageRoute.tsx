import { useEffect, useState } from 'react';
import { apiClient, Route, Path, Stop } from '../api/client';
import MoviChat from '../components/MoviChat';

interface CreateRouteModalState {
  isOpen: boolean;
}

interface ViewPathModalState {
  isOpen: boolean;
  pathId: number | null;
  pathName: string;
  stops: Stop[];
}

export default function ManageRoute() {
  const [routes, setRoutes] = useState<Route[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [createRouteModal, setCreateRouteModal] = useState<CreateRouteModalState>({
    isOpen: false,
  });
  const [viewPathModal, setViewPathModal] = useState<ViewPathModalState>({
    isOpen: false,
    pathId: null,
    pathName: '',
    stops: [],
  });
  const [paths, setPaths] = useState<Path[]>([]);
  const [selectedPathId, setSelectedPathId] = useState<string>('');
  const [shiftTime, setShiftTime] = useState<string>('');
  const [direction, setDirection] = useState<string>('');
  const [startPoint, setStartPoint] = useState<string>('');
  const [endPoint, setEndPoint] = useState<string>('');
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    loadRoutes();
  }, []);

  const loadRoutes = async () => {
    try {
      setLoading(true);
      const data = await apiClient.getRoutes();
      setRoutes(data);
      setError(null);
    } catch (err) {
      setError('Failed to load routes');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const openCreateRouteModal = async () => {
    setCreateRouteModal({ isOpen: true });
    setSelectedPathId('');
    setShiftTime('');
    setDirection('');
    setStartPoint('');
    setEndPoint('');

    try {
      const pathsData = await apiClient.getPaths();
      setPaths(pathsData);
    } catch (err) {
      console.error('Failed to load paths:', err);
    }
  };

  const closeCreateRouteModal = () => {
    setCreateRouteModal({ isOpen: false });
  };

  const handleCreateRoute = async () => {
    if (!selectedPathId || !shiftTime || !direction || !startPoint || !endPoint) {
      alert('Please fill all fields');
      return;
    }

    try {
      setActionLoading(true);
      await apiClient.createRouteFromPath({
        path_id: parseInt(selectedPathId),
        shift_time: shiftTime,
        direction: direction,
        start_point: startPoint,
        end_point: endPoint,
      });
      closeCreateRouteModal();
      await loadRoutes();
    } catch (err) {
      console.error('Failed to create route:', err);
      alert('Failed to create route');
    } finally {
      setActionLoading(false);
    }
  };

  const openViewPathModal = async (pathId: number, pathName: string) => {
    setViewPathModal({ isOpen: true, pathId, pathName, stops: [] });

    try {
      const stopsData = await apiClient.getPathStops(pathId);
      setViewPathModal((prev) => ({ ...prev, stops: stopsData }));
    } catch (err) {
      console.error('Failed to load path stops:', err);
    }
  };

  const closeViewPathModal = () => {
    setViewPathModal({ isOpen: false, pathId: null, pathName: '', stops: [] });
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <div className="flex justify-between items-center mb-6">
          <h1 className="text-3xl font-bold">Manage Routes</h1>
          <button
            onClick={openCreateRouteModal}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition"
          >
            Create Route from Path
          </button>
        </div>

        {loading && (
          <div className="text-center py-8">
            <p className="text-gray-600">Loading routes...</p>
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
                    Route ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Route Display Name
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Shift Time
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Direction
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Start Point
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    End Point
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {routes.map((route) => (
                  <tr key={route.route_id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      {route.route_id}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {route.route_display_name}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {route.shift_time}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {route.direction}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {route.start_point}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                      {route.end_point}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span
                        className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                          route.status === 'active'
                            ? 'bg-green-100 text-green-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}
                      >
                        {route.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <button
                        onClick={() => {
                          // Need to get path name from route - we'll use path_id for now
                          openViewPathModal(route.path_id, `Path ${route.path_id}`);
                        }}
                        className="text-blue-600 hover:text-blue-900"
                      >
                        View Path
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!loading && !error && routes.length === 0 && (
          <div className="text-center py-8">
            <p className="text-gray-600">No routes found</p>
          </div>
        )}
      </div>

      {/* Create Route from Path Modal */}
      {createRouteModal.isOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Create Route from Path</h2>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Path
                </label>
                <select
                  value={selectedPathId}
                  onChange={(e) => setSelectedPathId(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:border-blue-500"
                >
                  <option value="">Select a path...</option>
                  {paths.map((path) => (
                    <option key={path.path_id} value={path.path_id}>
                      {path.path_name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Shift Time
                </label>
                <input
                  type="text"
                  value={shiftTime}
                  onChange={(e) => setShiftTime(e.target.value)}
                  placeholder="e.g., Morning, Evening, 9AM-5PM"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Direction
                </label>
                <input
                  type="text"
                  value={direction}
                  onChange={(e) => setDirection(e.target.value)}
                  placeholder="e.g., North, South, Inbound"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Start Point
                </label>
                <input
                  type="text"
                  value={startPoint}
                  onChange={(e) => setStartPoint(e.target.value)}
                  placeholder="e.g., Downtown"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  End Point
                </label>
                <input
                  type="text"
                  value={endPoint}
                  onChange={(e) => setEndPoint(e.target.value)}
                  placeholder="e.g., Airport"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:border-blue-500"
                />
              </div>
            </div>

            <div className="flex gap-3 mt-6">
              <button
                onClick={handleCreateRoute}
                disabled={actionLoading}
                className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 disabled:bg-gray-400 transition"
              >
                {actionLoading ? 'Creating...' : 'Create Route'}
              </button>
              <button
                onClick={closeCreateRouteModal}
                disabled={actionLoading}
                className="flex-1 bg-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-400 transition"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* View Path Modal */}
      {viewPathModal.isOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Path Stops</h2>
            <p className="text-sm text-gray-600 mb-4">{viewPathModal.pathName}</p>

            {viewPathModal.stops.length === 0 ? (
              <p className="text-gray-500 text-center py-4">Loading stops...</p>
            ) : (
              <div className="space-y-2 max-h-96 overflow-y-auto">
                {viewPathModal.stops.map((stop, index) => (
                  <div
                    key={stop.stop_id}
                    className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg"
                  >
                    <div className="bg-blue-600 text-white w-8 h-8 rounded-full flex items-center justify-center font-semibold text-sm">
                      {index + 1}
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-gray-900">{stop.name}</p>
                      <p className="text-xs text-gray-500">
                        {stop.latitude.toFixed(4)}, {stop.longitude.toFixed(4)}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="mt-6">
              <button
                onClick={closeViewPathModal}
                className="w-full bg-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-400 transition"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      <MoviChat currentPage="ManageRoute" />
    </div>
  );
}
