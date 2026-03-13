# RunaRoute - App de Rutas para Correr

## 1. Project Overview

**Nombre**: RunaRoute  
**Tipo**: Web Application (MVP)  
**Funcionalidad**: Generar, visualizar y guardar rutas para correr con métricas de dificultad  
**Usuario objetivo**: Corredores urbanos y de montaña que buscan rutas nuevas

---

## 2. Technical Stack

| Capa | Tecnología |
|------|------------|
| Backend | FastAPI (Python 3.10+) |
| Frontend | React 18 + Vite |
| Mapas | Leaflet + OpenStreetMap |
| Auth | JWT (propio) + Google OAuth |
| Database | SQLite (MVP) |
| Routing | OpenRouteService API |
| Elevation | OpenTopoData API |

---

## 3. UI/UX Specification

### Layout Structure

**Pages**:
1. **Home** - Landing con acceso a login/register + mapa de búsqueda
2. **Generator** - Buscador de rutas con resultados
3. **Saved Routes** - Lista de rutas guardadas por el usuario

**Responsive Breakpoints**:
- Mobile: < 768px
- Desktop: >= 768px

### Visual Design

**Colors**:
- Primary: `#22c55e` (green-500)
- Primary Dark: `#16a34a` (green-600)
- Secondary: `#1e293b` (slate-800)
- Background: `#f8fafc` (slate-50)
- Surface: `#ffffff`
- Text Primary: `#1e293b`
- Text Secondary: `#64748b`
- Error: `#ef4444`
- Success: `#22c55e`

**Typography**:
- Font Family: System UI (`-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif`)
- Headings: 24px (h1), 20px (h2), 16px (h3)
- Body: 14px
- Small: 12px

**Spacing**:
- Base unit: 4px
- Margins: 16px (mobile), 24px (desktop)
- Padding: 12px (buttons), 16px (cards)

### Components

**Navbar**:
- Logo (texto "RunaRoute")
- Links: Generator, Mis Rutas
- Auth: Login/Register o usuario + logout

**Route Card**:
- Nombre de ruta
- Distancia (km)
- Desnivel (m)
- Dificultad (Easy/Medium/Hard)
- Botón "Guardar"
- Botón "Ver en mapa"

**Map Component**:
- Full width en móvil, sidebar en desktop
- Controles de zoom
- Marcador de inicio
- Polyline de ruta

**Auth Forms**:
- Login: Email, Password, botón "Login", link a register
- Register: Email, Password, Confirm Password, botón "Register"
- Google: Botón "Continuar con Google"

---

## 4. Functionality Specification

### Authentication

**Registro**:
- Email (validado formato)
- Password (mínimo 6 caracteres)
- Retorna JWT token

**Login**:
- Email + Password
- Retorna JWT token

**Google OAuth**:
- Botón que redirige a Google
- Callback con token de Google
- Intercambio por JWT nuestro

**Protección**:
- Rutas `/api/routes/saved` requieren token válido
- Token en header `Authorization: Bearer <token>`

### Route Generation

**Input**:
- Latitud/Longitud (punto de inicio)
- Distancia objetivo: 5km, 10km, 15km, custom
- Tipo: loop (circuito)

**Proceso**:
1. Generar waypoints aleatorios dentro del radio
2. Llamar a ORS para obtener ruta
3. Obtener elevación de cada punto
4. Calcular desnivel acumulado
5. Calcular score de dificultad

**Output**:
- Lista de 5-10 rutas candidatas
- Para cada ruta:
  - id
  - distancia_km
  - elevation_m (desnivel positivo)
  - duration_min (tiempo estimado)
  - difficulty (easy/medium/hard)
  - geometry (polyline)
  - gpx_data

### Saved Routes

**Guardar**:
- POST /api/routes/saved
- Body: name, distance_km, elevation_m, difficulty, geometry, gpx_data

**Listar**:
- GET /api/routes/saved
- Retorna lista de rutas del usuario autenticado

**Eliminar**:
- DELETE /api/routes/saved/{id}

### Difficulty Score

```
difficulty = distancia_km * 1.0 + (desnivel_m / 100) * 1.5

- Easy: difficulty < 5
- Medium: 5 <= difficulty < 10
- Hard: difficulty >= 10
```

---

## 5. API Endpoints

### Auth
```
POST /api/auth/register
  Body: { "email": "user@test.com", "password": "123456" }
  Response: { "access_token": "...", "token_type": "bearer" }

POST /api/auth/login
  Body: { "email": "user@test.com", "password": "123456" }
  Response: { "access_token": "...", "token_type": "bearer" }

GET /api/auth/me
  Headers: Authorization: Bearer <token>
  Response: { "id": 1, "email": "user@test.com" }
```

### Routes
```
GET /api/routes/generate?lat=40.4&lng=-3.7&distance=10
  Response: [{ "id": "...", "distance_km": 10.2, "elevation_m": 85, "duration_min": 55, "difficulty": "medium", "geometry": "..." }]

POST /api/routes/saved
  Headers: Authorization: Bearer <token>
  Body: { "name": "Mi ruta", "distance_km": 10.2, "elevation_m": 85, "difficulty": "medium", "geometry": "...", "gpx_data": "..." }
  Response: { "id": 1, "name": "Mi ruta", ... }

GET /api/routes/saved
  Headers: Authorization: Bearer <token>
  Response: [{ "id": 1, "name": "Mi ruta", "distance_km": 10.2, ... }]

DELETE /api/routes/saved/{id}
  Headers: Authorization: Bearer <token>
  Response: { "deleted": true }
```

---

## 6. Acceptance Criteria

- [ ] Usuario puede registrarse con email/password
- [ ] Usuario puede hacer login y recibe token JWT
- [ ] Usuario puede generar rutas desde un punto
- [ ] Las rutas muestran distancia, desnivel, dificultad
- [ ] Usuario puede ver rutas en el mapa
- [ ] Usuario puede guardar rutas (requiere auth)
- [ ] Usuario puede ver sus rutas guardadas
- [ ] Usuario puede eliminar rutas guardadas
- [ ] La app es responsive (móvil + desktop)
