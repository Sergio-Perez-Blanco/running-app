import { useState } from 'react';
import { Map } from '../components/Map';
import { RouteCard } from '../components/RouteCard';
import { useAuth } from '../AuthContext';
import { routesApi, geocodeApi, type SearchResult } from '../api';
import type { Route, SavedRoute, SavedRouteCreate } from '../types';
import './Generator.css';

export function Generator() {
  const { isAuthenticated } = useAuth();
  const [lat, setLat] = useState(40.416775);
  const [lng, setLng] = useState(-3.703790);
  const [distance, setDistance] = useState(10);
  const [routes, setRoutes] = useState<Route[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedRoute, setSelectedRoute] = useState<Route | SavedRoute | null>(null);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [searching, setSearching] = useState(false);

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    setSearching(true);
    try {
      const results = await geocodeApi.search(searchQuery);
      setSearchResults(results);
    } catch (error) {
      console.error('Search error:', error);
    } finally {
      setSearching(false);
    }
  };

  const handleSelectPlace = (result: SearchResult) => {
    setLat(parseFloat(result.lat));
    setLng(parseFloat(result.lon));
    setSearchResults([]);
    setSearchQuery(result.display_name.split(',')[0]);
  };

  const handleMapClick = (clickLat: number, clickLng: number) => {
    setLat(clickLat);
    setLng(clickLng);
    setSearchQuery('');
    setSearchResults([]);
  };

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const generatedRoutes = await routesApi.generate(lat, lng, distance);
      setRoutes(generatedRoutes);
      setSavedIds(new Set());
    } catch (error) {
      console.error('Error generating routes:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (route: Route) => {
    if (!isAuthenticated) {
      alert('Debes iniciar sesión para guardar rutas');
      return;
    }
    
    try {
      const saveData: SavedRouteCreate = {
        name: `Ruta ${route.distance_km}km`,
        distance_km: route.distance_km,
        elevation_m: route.elevation_m,
        duration_min: route.duration_min,
        difficulty: route.difficulty,
        geometry: route.geometry,
        gpx_data: null
      };
      await routesApi.save(saveData);
      setSavedIds(prev => new Set(prev).add(route.id));
      alert('Ruta guardada correctamente');
    } catch (error) {
      console.error('Error saving route:', error);
      alert('Error al guardar la ruta');
    }
  };

  const handleViewMap = (route: Route | SavedRoute) => {
    setSelectedRoute(route);
  };

  const getDemoRouteCoords = (route: Route | SavedRoute): { lat: number; lng: number }[] => {
    if (!route.geometry || route.geometry.startsWith('demo')) {
      const baseLat = lat;
      const baseLng = lng;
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

  return (
    <div className="generator">
      <div className="generator-sidebar">
        <h2>Generar Rutas</h2>
        
        <div className="search-form">
          <div className="form-group">
            <label>Buscar ciudad</label>
            <div className="search-box">
              <input
                type="text"
                placeholder="Madrid, Barcelona, Valencia..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              />
              <button 
                type="button" 
                className="btn-search"
                onClick={handleSearch}
                disabled={searching}
              >
                {searching ? '...' : 'Buscar'}
              </button>
            </div>
            {searchResults.length > 0 && (
              <ul className="search-results">
                {searchResults.map((result) => (
                  <li key={result.place_id} onClick={() => handleSelectPlace(result)}>
                    {result.display_name}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Latitud</label>
              <input
                type="number"
                step="0.0001"
                value={lat}
                onChange={(e) => setLat(parseFloat(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Longitud</label>
              <input
                type="number"
                step="0.0001"
                value={lng}
                onChange={(e) => setLng(parseFloat(e.target.value))}
              />
            </div>
          </div>
          
          <div className="form-group">
            <label>Distancia (km)</label>
            <select value={distance} onChange={(e) => setDistance(parseInt(e.target.value))}>
              <option value={5}>5 km</option>
              <option value={10}>10 km</option>
              <option value={15}>15 km</option>
              <option value={21}>21 km (Media Maratón)</option>
              <option value={42}>42 km (Maratón)</option>
            </select>
          </div>
          
          <button 
            className="btn-generate" 
            onClick={handleGenerate}
            disabled={loading}
          >
            {loading ? 'Generando...' : 'Generar Rutas'}
          </button>
        </div>

        {routes.length > 0 && (
          <div className="routes-list">
            <h3>Rutas encontradas</h3>
            {routes.map((route) => (
              <RouteCard
                key={route.id}
                route={route}
                onSave={handleSave}
                onViewMap={handleViewMap}
                showSave={isAuthenticated}
                isSaved={savedIds.has(route.id)}
              />
            ))}
          </div>
        )}
      </div>
      
      <div className="generator-map">
        <Map
          center={[lat, lng]}
          zoom={13}
          onMapClick={handleMapClick}
          route={selectedRoute ? getDemoRouteCoords(selectedRoute) : undefined}
        />
      </div>
    </div>
  );
}
