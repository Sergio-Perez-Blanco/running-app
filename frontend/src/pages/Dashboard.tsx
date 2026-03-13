import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { stravaApi, type StravaDashboardData } from '../api';
import { useAuth } from '../AuthContext';
import './Dashboard.css';

export function Dashboard() {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [daysBack, setDaysBack] = useState(56);
  const [data, setData] = useState<StravaDashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
  }, [isAuthenticated, navigate]);

  useEffect(() => {
    const load = async () => {
      if (!isAuthenticated) return;
      setLoading(true);
      try {
        const dashboard = await stravaApi.dashboard(daysBack);
        setData(dashboard);
      } catch {
        setData(null);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [isAuthenticated, daysBack]);

  const maxWeeklyDistance = useMemo(() => {
    if (!data?.weekly_distance?.length) return 1;
    return Math.max(...data.weekly_distance.map((w) => w.distance_km), 1);
  }, [data]);

  if (loading) {
    return <div className="dashboard-loading">Cargando dashboard...</div>;
  }

  if (!data?.connected) {
    return (
      <div className="dashboard-empty">
        <h2>Dashboard de Entrenamiento</h2>
        <p>Conecta Strava para ver tus graficas y estadisticas.</p>
        <Link to="/integrations" className="dashboard-link-button">Ir a Integraciones</Link>
      </div>
    );
  }

  return (
    <div className="dashboard-page">
      <div className="dashboard-header">
        <h1>Dashboard de Entrenamiento</h1>
        <div className="dashboard-controls">
          <label>Periodo</label>
          <select value={daysBack} onChange={(e) => setDaysBack(parseInt(e.target.value, 10))}>
            <option value={28}>Ultimos 28 dias</option>
            <option value={56}>Ultimas 8 semanas</option>
            <option value={84}>Ultimas 12 semanas</option>
          </select>
        </div>
      </div>

      <section className="dashboard-kpis">
        <article className="kpi-card">
          <h3>Runs</h3>
          <p>{data.summary?.total_runs ?? 0}</p>
        </article>
        <article className="kpi-card">
          <h3>Distancia</h3>
          <p>{data.summary?.total_distance_km ?? 0} km</p>
        </article>
        <article className="kpi-card">
          <h3>Tiempo</h3>
          <p>{Math.round(data.summary?.total_time_min ?? 0)} min</p>
        </article>
        <article className="kpi-card">
          <h3>Ritmo medio</h3>
          <p>{data.summary?.avg_pace_min_per_km ?? 'N/D'} min/km</p>
        </article>
      </section>

      <section className="dashboard-grid">
        <div className="dashboard-panel">
          <h2>Distancia por semana</h2>
          <div className="weekly-bars">
            {data.weekly_distance.map((week) => {
              const width = Math.max((week.distance_km / maxWeeklyDistance) * 100, 3);
              return (
                <div key={week.week_start} className="bar-row">
                  <span className="bar-label">{week.week_start}</span>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${width}%` }} />
                  </div>
                  <span className="bar-value">{week.distance_km} km</span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="dashboard-panel">
          <h2>Tendencia de ritmo (ultimas 10)</h2>
          <div className="pace-list">
            {data.pace_trend.map((point) => (
              <div key={`${point.date}-${point.pace_min_per_km}`} className="pace-item">
                <span>{point.date}</span>
                <strong>{point.pace_min_per_km} min/km</strong>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="dashboard-panel">
        <h2>Ultimos entrenamientos</h2>
        <div className="runs-table-wrap">
          <table className="runs-table">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Nombre</th>
                <th>Distancia</th>
                <th>Tiempo</th>
                <th>Ritmo</th>
                <th>Desnivel</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_runs.map((run) => (
                <tr key={`${run.date}-${run.name}-${run.distance_km}`}>
                  <td>{run.date}</td>
                  <td>{run.name}</td>
                  <td>{run.distance_km} km</td>
                  <td>{run.moving_time_min} min</td>
                  <td>{run.pace_min_per_km} min/km</td>
                  <td>{run.elevation_m} m</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
