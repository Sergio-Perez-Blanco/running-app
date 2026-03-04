import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Map } from '../components/Map';
import { RouteCard } from '../components/RouteCard';
import { useAuth } from '../AuthContext';
import { routesApi } from '../api';
import type { Route, SavedRoute } from '../types';
import './SavedRoutes.css';

export function SavedRoutes() {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [routes, setRoutes] = useState<SavedRoute[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedRoute, setSelectedRoute] = useState<SavedRoute | null>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
    
    loadRoutes();
  }, [isAuthenticated]);

  const loadRoutes = async () => {
    try {
      const data = await routesApi.getSaved();
      setRoutes(data);
    } catch (error) {
      console.error('Error loading routes:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('¿Estás seguro de que quieres eliminar esta ruta?')) return;
    
    try {
      await routesApi.delete(id);
      setRoutes(routes.filter(r => r.id !== id));
    } catch (error) {
      console.error('Error deleting route:', error);
    }
  };

  const handleViewMap = (route: Route | SavedRoute) => {
    setSelectedRoute(route as SavedRoute);
  };

  const getRouteCoords = (route: SavedRoute): { lat: number; lng: number }[] => {
    if (!route.geometry || route.geometry.startsWith('demo')) {
      const baseLat = 40.416775;
      const baseLng = -3.703790;
      const d = route.distance_km / 111;
      
      return [
        { lat: baseLat, lng: baseLng },
        { lat: baseLat + d * 0.5, lng: baseLng + d * 0.5 },
        { lat: baseLat + d, lng: baseLng },
        { lat: baseLat + d * 0.5, lng: baseLng - d * 0.5 },
        { lat: baseLat, lng: baseLng }
      ];
    }
    
    try {
      const parsed = JSON.parse(route.geometry);
      if (parsed.geometry && parsed.geometry.coordinates) {
        return parsed.geometry.coordinates.map((c: number[]) => ({ lat: c[1], lng: c[0] }));
      }
    } catch {
      return [];
    }
    
    return [];
  };

  if (loading) {
    return <div className="saved-loading">Cargando...</div>;
  }

  return (
    <div className="saved-routes">
      <div className="saved-sidebar">
        <h2>Mis Rutas Guardadas</h2>
        
        {routes.length === 0 ? (
          <div className="empty-state">
            <p>No tienes rutas guardadas</p>
            <a href="/generator" className="btn-hero">
              Generar Rutas
            </a>
          </div>
        ) : (
          <div className="routes-list">
            {routes.map((route) => (
              <RouteCard
                key={route.id}
                route={route}
                onDelete={handleDelete}
                onViewMap={handleViewMap}
                showDelete
              />
            ))}
          </div>
        )}
      </div>
      
      <div className="saved-map">
        <Map
          route={selectedRoute ? getRouteCoords(selectedRoute) : undefined}
        />
      </div>
    </div>
  );
}
