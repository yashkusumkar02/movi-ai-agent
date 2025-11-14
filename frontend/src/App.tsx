import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import BusDashboard from './pages/BusDashboard';
import ManageRoute from './pages/ManageRoute';

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        {/* Navigation */}
        <nav className="bg-white shadow-sm">
          <div className="container mx-auto px-4">
            <div className="flex items-center justify-between h-16">
              <div className="flex items-center space-x-8">
                <h1 className="text-xl font-bold text-blue-600">Movi</h1>
                <div className="flex space-x-4">
                  <Link
                    to="/"
                    className="text-gray-700 hover:text-blue-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    Bus Dashboard
                  </Link>
                  <Link
                    to="/manage-route"
                    className="text-gray-700 hover:text-blue-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    Manage Route
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </nav>

        {/* Routes */}
        <Routes>
          <Route path="/" element={<BusDashboard />} />
          <Route path="/manage-route" element={<ManageRoute />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
