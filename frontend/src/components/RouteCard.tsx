import type { Route, SavedRoute } from '../types';
import './RouteCard.css';

interface RouteCardProps {
  route: Route | SavedRoute;
  onSave?: (route: Route) => void;
  onDelete?: (id: number) => void;
  onViewMap?: (route: Route | SavedRoute) => void;
  showSave?: boolean;
  showDelete?: boolean;
  isSaved?: boolean;
}

export function RouteCard({ 
  route, 
  onSave, 
  onDelete, 
  onViewMap, 
  showSave = false,
  showDelete = false,
  isSaved = false
}: RouteCardProps) {
  const getDifficultyColor = (difficulty: string) => {
    switch (difficulty) {
      case 'easy': return '#22c55e';
      case 'medium': return '#f59e0b';
      case 'hard': return '#ef4444';
      default: return '#64748b';
    }
  };

  const difficultyLabel = {
    easy: 'Fácil',
    medium: 'Media',
    hard: 'Difícil'
  };

  const routeName = 'name' in route && route.name ? route.name : `Ruta ${route.distance_km}km`;
  const routeId = 'id' in route ? route.id : 0;
  const isDemoRoute = 'source' in route && route.source === 'demo';

  return (
    <div className="route-card">
      <div className="route-header">
        <h3 className="route-name">{routeName}</h3>
        <div>
          <span
            className="route-difficulty"
            style={{ backgroundColor: getDifficultyColor(route.difficulty) }}
          >
            {difficultyLabel[route.difficulty as keyof typeof difficultyLabel] || route.difficulty}
          </span>
          {isDemoRoute && <span className="route-source-badge">Simulada</span>}
        </div>
      </div>
      
      <div className="route-stats">
        <div className="stat">
          <span className="stat-value">{route.distance_km}</span>
          <span className="stat-label">km</span>
        </div>
        <div className="stat">
          <span className="stat-value">{route.elevation_m}</span>
          <span className="stat-label">m ↑</span>
        </div>
        <div className="stat">
          <span className="stat-value">{Math.round(route.duration_min || 0)}</span>
          <span className="stat-label">min</span>
        </div>
      </div>
      
      <div className="route-actions">
        {showSave && onSave && !isSaved && (
          <button 
            className="btn-save"
            onClick={() => onSave(route as Route)}
          >
            Guardar
          </button>
        )}
        {showDelete && onDelete && typeof routeId === 'number' && (
          <button 
            className="btn-delete"
            onClick={() => onDelete(routeId)}
          >
            Eliminar
          </button>
        )}
        {onViewMap && (
          <button 
            className="btn-view"
            onClick={() => onViewMap(route)}
          >
            Ver en Mapa
          </button>
        )}
      </div>
    </div>
  );
}
