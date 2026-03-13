import axios from 'axios';
import type { AuthResponse, User, Route, SavedRoute } from './types';

const API_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export interface SearchResult {
  place_id: number;
  lat: string;
  lon: string;
  display_name: string;
}

export interface FitbitStatus {
  connected: boolean;
  average_pace_min_per_km: number | null;
  last_sync_at: string | null;
}

export interface StravaStatus {
  connected: boolean;
  average_pace_min_per_km: number | null;
  last_sync_at: string | null;
}

export interface PersonalPaceStatus {
  source: 'fitbit' | 'strava' | null;
  average_pace_min_per_km: number | null;
}

export interface StravaDashboardSummary {
  total_runs: number;
  total_distance_km: number;
  total_time_min: number;
  avg_pace_min_per_km: number | null;
  avg_elevation_m: number;
}

export interface StravaDashboardData {
  connected: boolean;
  summary: StravaDashboardSummary | null;
  weekly_distance: { week_start: string; distance_km: number }[];
  pace_trend: { date: string; pace_min_per_km: number }[];
  recent_runs: {
    name: string;
    date: string;
    distance_km: number;
    moving_time_min: number;
    pace_min_per_km: number;
    elevation_m: number;
  }[];
}

export const geocodeApi = {
  search: async (query: string): Promise<SearchResult[]> => {
    const response = await axios.get('https://nominatim.openstreetmap.org/search', {
      params: {
        q: query,
        format: 'json',
        limit: 5
      },
      headers: {
        'User-Agent': 'RunaRoute/1.0'
      }
    });
    return response.data;
  }
};

export const authApi = {
  register: async (email: string, password: string): Promise<AuthResponse> => {
    const response = await api.post('/auth/register', { email, password });
    return response.data;
  },

  login: async (email: string, password: string): Promise<AuthResponse> => {
    const response = await api.post('/auth/login', { email, password });
    return response.data;
  },

  me: async (): Promise<User> => {
    const response = await api.get('/auth/me');
    return response.data;
  },
};

export const routesApi = {
  generate: async (
    lat: number,
    lng: number,
    distance: number,
    options?: {
      paceMinPerKm?: number;
      usePersonalPace?: boolean;
      paceSource?: 'auto' | 'fitbit' | 'strava';
    }
  ): Promise<Route[]> => {
    const response = await api.get('/routes/generate', {
      params: {
        lat,
        lng,
        distance,
        pace_min_per_km: options?.paceMinPerKm,
        use_personal_pace: options?.usePersonalPace,
        pace_source: options?.paceSource,
      },
    });
    return response.data;
  },

  save: async (route: Omit<SavedRoute, 'id' | 'created_at'>): Promise<SavedRoute> => {
    const response = await api.post('/routes/saved', route);
    return response.data;
  },

  getSaved: async (): Promise<SavedRoute[]> => {
    const response = await api.get('/routes/saved');
    return response.data;
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/routes/saved/${id}`);
  },
};

export const fitbitApi = {
  getConnectUrl: async (redirectUri: string): Promise<string> => {
    const response = await api.get('/integrations/fitbit/connect', {
      params: { redirect_uri: redirectUri },
    });
    return response.data.authorize_url;
  },

  completeCallback: async (code: string, redirectUri: string): Promise<void> => {
    await api.post('/integrations/fitbit/callback', {
      code,
      redirect_uri: redirectUri,
    });
  },

  status: async (): Promise<FitbitStatus> => {
    const response = await api.get('/integrations/fitbit/status');
    return response.data;
  },

  sync: async (): Promise<FitbitStatus> => {
    const response = await api.post('/integrations/fitbit/sync');
    return response.data;
  },

  disconnect: async (): Promise<void> => {
    await api.delete('/integrations/fitbit/disconnect');
  },
};

export const stravaApi = {
  getConnectUrl: async (redirectUri: string): Promise<string> => {
    const response = await api.get('/integrations/strava/connect', {
      params: { redirect_uri: redirectUri },
    });
    return response.data.authorize_url;
  },

  completeCallback: async (code: string): Promise<void> => {
    await api.post('/integrations/strava/callback', { code });
  },

  status: async (): Promise<StravaStatus> => {
    const response = await api.get('/integrations/strava/status');
    return response.data;
  },

  sync: async (): Promise<StravaStatus> => {
    const response = await api.post('/integrations/strava/sync');
    return response.data;
  },

  disconnect: async (): Promise<void> => {
    await api.delete('/integrations/strava/disconnect');
  },

  dashboard: async (daysBack = 56): Promise<StravaDashboardData> => {
    const response = await api.get('/integrations/strava/dashboard', {
      params: { days_back: daysBack },
    });
    return response.data;
  },
};

export const paceApi = {
  status: async (preferredSource: 'auto' | 'fitbit' | 'strava' = 'auto'): Promise<PersonalPaceStatus> => {
    const response = await api.get('/integrations/pace/status', {
      params: { preferred_source: preferredSource },
    });
    return response.data;
  },
};

export default api;
