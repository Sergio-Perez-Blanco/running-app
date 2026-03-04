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
  generate: async (lat: number, lng: number, distance: number): Promise<Route[]> => {
    const response = await api.get('/routes/generate', {
      params: { lat, lng, distance },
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

export default api;
