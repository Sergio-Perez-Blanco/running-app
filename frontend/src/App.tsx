import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './AuthContext';
import { Navbar } from './components/Navbar';
import { Home } from './pages/Home';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { Generator } from './pages/Generator';
import { SavedRoutes } from './pages/SavedRoutes';
import { FitbitCallback } from './pages/FitbitCallback';
import { StravaCallback } from './pages/StravaCallback';
import { Integrations } from './pages/Integrations';
import { Dashboard } from './pages/Dashboard';
import './App.css';

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="app">
          <Navbar />
          <main className="main-content">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/generator" element={<Generator />} />
              <Route path="/saved" element={<SavedRoutes />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/integrations" element={<Integrations />} />
              <Route path="/fitbit/callback" element={<FitbitCallback />} />
              <Route path="/strava/callback" element={<StravaCallback />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
