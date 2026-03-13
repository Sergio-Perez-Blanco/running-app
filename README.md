# RunaRoute ⚡🏃

> **Disclaimer**: Este README fue generado por IA y puede contener errores, imprecisiones o información desactualizada. Por favor, verifica la información antes de usar el proyecto en producción.

## Descripción

**RunaRoute** es una aplicación web para generar, visualizar y guardar rutas para correr. Los usuarios pueden buscar ciudades, generar rutas circulares de diferentes distancias y guardarlas para uso posterior.

## Stack Tecnológico

| Capa | Tecnología |
|------|------------|
| Backend | FastAPI (Python 3.10+) |
| Frontend | React 18 + Vite + TypeScript |
| Mapas | Leaflet + OpenStreetMap |
| Auth | JWT (JSON Web Tokens) |
| Database | SQLite |
| Routing | OSRM (OpenSource Routing Machine) |
| Elevación | OpenTopoData API |

## Estructura del Proyecto

```
running-app/
├── backend/                 # API REST con FastAPI
│   ├── app/
│   │   ├── main.py        # Punto de entrada
│   │   ├── config.py      # Configuración
│   │   ├── database.py    # Conexión SQLite
│   │   ├── models.py      # Modelos SQLAlchemy
│   │   ├── schemas.py     # Esquemas Pydantic
│   │   ├── auth.py        # Autenticación JWT
│   │   └── routers/       # Endpoints de la API
│   │       ├── auth.py    # Register/Login
│   │       └── routes.py  # Generación de rutas
│   ├── requirements.txt
│   └── runaroute.db       # Base de datos SQLite
│
├── frontend/              # Aplicación React
│   ├── src/
│   │   ├── api.ts        # Cliente Axios
│   │   ├── types.ts      # Tipos TypeScript
│   │   ├── AuthContext.tsx # Estado de autenticación
│   │   ├── components/    # Componentes reutilizables
│   │   │   ├── Map.tsx   # Mapa Leaflet
│   │   │   ├── Navbar.tsx
│   │   │   └── RouteCard.tsx
│   │   └── pages/        # Páginas principales
│   │       ├── Home.tsx
│   │       ├── Login.tsx
│   │       ├── Register.tsx
│   │       ├── Generator.tsx
│   │       └── SavedRoutes.tsx
│   ├── package.json
│   └── vite.config.ts
│
├── SPEC.md               # Especificaciones del proyecto
└── README.md
```

## Requisitos Previos

- Python 3.10+
- Node.js 18+
- npm o yarn

## Instalación y Ejecución

### 1. Clonar el proyecto

```bash
cd C:\proyectos\running-app
```

### 2. Configurar el Backend

```bash
cd backend

# Crear entorno virtual (opcional pero recomendado)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt

# Copiar archivo de configuración
copy .env.example .env
# (No requiere API key para el modo demo)
```

### 3. Ejecutar el Backend

```bash
uvicorn app.main:app --reload
```

El backend estará disponible en: http://localhost:8000

### 4. Ejecutar el Frontend

```bash
cd frontend

# Instalar dependencias
npm install

# Ejecutar en desarrollo
npm run dev
```

El frontend estará disponible en: http://localhost:5173

## API Endpoints

### Autenticación

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/api/auth/register` | Registrar nuevo usuario |
| POST | `/api/auth/login` | Iniciar sesión |
| GET | `/api/auth/me` | Obtener usuario actual |

### Rutas

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/api/routes/generate` | Generar rutas (lat, lng, distance, pace_min_per_km?, use_personal_pace?, pace_source?) |
| POST | `/api/routes/saved` | Guardar ruta (requiere auth) |
| GET | `/api/routes/saved` | Listar rutas guardadas (requiere auth) |
| DELETE | `/api/routes/saved/{id}` | Eliminar ruta (requiere auth) |
| GET | `/api/integrations/fitbit/connect` | URL OAuth de Fitbit (requiere auth) |
| POST | `/api/integrations/fitbit/callback` | Intercambiar code OAuth (requiere auth) |
| POST | `/api/integrations/fitbit/sync` | Sincronizar actividades y pace medio (requiere auth) |
| GET | `/api/integrations/fitbit/status` | Estado conexión Fitbit (requiere auth) |
| DELETE | `/api/integrations/fitbit/disconnect` | Desconectar Fitbit (requiere auth) |
| GET | `/api/integrations/strava/connect` | URL OAuth de Strava (requiere auth) |
| POST | `/api/integrations/strava/callback` | Intercambiar code OAuth (requiere auth) |
| POST | `/api/integrations/strava/sync` | Sincronizar actividades y pace medio (requiere auth) |
| GET | `/api/integrations/strava/status` | Estado conexión Strava (requiere auth) |
| GET | `/api/integrations/strava/dashboard` | Datos agregados para dashboard de entrenamientos |
| DELETE | `/api/integrations/strava/disconnect` | Desconectar Strava (requiere auth) |
| GET | `/api/integrations/pace/status` | Obtener ritmo personalizado disponible (requiere auth) |

## Funcionalidades

- ✅ **Registro/Login** - Autenticación con email y password
- ✅ **Búsqueda de ciudades** - Geocodificación con Nominatim (OpenStreetMap)
- ✅ **Generación de rutas** - Creación de bucles.circulares usando OSRM
- ✅ **Visualización en mapa** - Mapa interactivo con Leaflet
- ✅ **Guardar rutas** - Almacenamiento en SQLite
- ✅ **Gestión de rutas** - Ver y eliminar rutas guardadas
- ✅ **Métricas** - Distancia, desnivel, duración y dificultad

## Dificultad de Rutas

La dificultad se calcula con la fórmula:

```
dificultad = distancia_km + (desnivel_m / 100) * 1.5
```

| Dificultad | Puntuación |
|------------|------------|
| Fácil | < 5 |
| Media | 5 - 10 |
| Difícil | > 10 |

## APIs Gratuitas Utilizadas

- **OSRM** (router.project-osrm.org) - Routing para peatones
- **OpenTopoData** (api.opentopodata.org) - Datos de elevación
- **Nominatim** (nominatim.openstreetmap.org) - Geocodificación
- **OpenStreetMap** - Mapas

*Nota: Estos servicios públicos pueden tener límites de uso.*

## Notas Importantes

1. **Servicios externos**: La app depende de APIs públicas gratuitas que pueden tener limitaciones o estar temporalmente no disponibles.

2. **Modo demo**: Si los servicios de routing no están disponibles, el sistema usará datos de demostración.

3. **Producción**: Para uso en producción, considera:
   - Auto-alojar OSRM
   - Usar una API de elevación propia
   - Implementar caché para reducir llamadas
   - Migrar a PostgreSQL

4. **Seguridad**: 
   - Los passwords se hashean con bcrypt
   - Los tokens JWT expiran en 24h
   - En producción, cambia el `SECRET_KEY` en `.env`

## Licencia

MIT License - Ver archivo LICENSE

## Autores

Proyecto creado con asistencia de IA.
