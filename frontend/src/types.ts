export interface User {
  id: number;
  email: string;
  created_at: string;
}

export interface Route {
  id: string;
  distance_km: number;
  elevation_m: number;
  duration_min: number;
  difficulty: string;
  geometry: string;
  source: 'ors' | 'osrm' | 'demo';
}

export interface SavedRoute {
  id: number;
  name: string;
  distance_km: number;
  elevation_m: number;
  duration_min: number | null;
  difficulty: string;
  geometry: string | null;
  gpx_data: string | null;
  created_at: string;
}

export interface SavedRouteCreate {
  name: string;
  distance_km: number;
  elevation_m: number;
  duration_min: number | null;
  difficulty: string;
  geometry: string | null;
  gpx_data: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
}

export interface RouteGenerateParams {
  lat: number;
  lng: number;
  distance: number;
}
