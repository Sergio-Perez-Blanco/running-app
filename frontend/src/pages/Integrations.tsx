import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { fitbitApi, stravaApi, type FitbitStatus, type StravaStatus } from '../api';
import { useAuth } from '../AuthContext';
import './Integrations.css';

export function Integrations() {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [fitbitStatus, setFitbitStatus] = useState<FitbitStatus | null>(null);
  const [stravaStatus, setStravaStatus] = useState<StravaStatus | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    const loadStatus = async () => {
      setLoading(true);
      try {
        const [fitbit, strava] = await Promise.all([fitbitApi.status(), stravaApi.status()]);
        setFitbitStatus(fitbit);
        setStravaStatus(strava);
      } catch {
        setFitbitStatus(null);
        setStravaStatus(null);
      } finally {
        setLoading(false);
      }
    };

    loadStatus();
  }, [isAuthenticated, navigate]);

  const handleConnectFitbit = async () => {
    try {
      const redirectUri = `${window.location.origin}/fitbit/callback`;
      const authorizeUrl = await fitbitApi.getConnectUrl(redirectUri);
      window.location.href = authorizeUrl;
    } catch {
      alert('No se pudo iniciar conexión con Fitbit');
    }
  };

  const handleSyncFitbit = async () => {
    try {
      const synced = await fitbitApi.sync();
      setFitbitStatus(synced);
      alert('Fitbit sincronizado');
    } catch {
      alert('No se pudo sincronizar Fitbit');
    }
  };

  const handleDisconnectFitbit = async () => {
    if (!confirm('¿Desconectar Fitbit?')) return;
    try {
      await fitbitApi.disconnect();
      setFitbitStatus({ connected: false, average_pace_min_per_km: null, last_sync_at: null });
    } catch {
      alert('No se pudo desconectar Fitbit');
    }
  };

  const handleConnectStrava = async () => {
    try {
      const redirectUri = `${window.location.origin}/strava/callback`;
      const authorizeUrl = await stravaApi.getConnectUrl(redirectUri);
      window.location.href = authorizeUrl;
    } catch {
      alert('No se pudo iniciar conexión con Strava');
    }
  };

  const handleSyncStrava = async () => {
    try {
      const synced = await stravaApi.sync();
      setStravaStatus(synced);
      alert('Strava sincronizado');
    } catch {
      alert('No se pudo sincronizar Strava');
    }
  };

  const handleDisconnectStrava = async () => {
    if (!confirm('¿Desconectar Strava?')) return;
    try {
      await stravaApi.disconnect();
      setStravaStatus({ connected: false, average_pace_min_per_km: null, last_sync_at: null });
    } catch {
      alert('No se pudo desconectar Strava');
    }
  };

  if (loading) {
    return <div className="integrations-loading">Cargando integraciones...</div>;
  }

  return (
    <div className="integrations-page">
      <div className="integrations-wrapper">
        <h1>Perfil e Integraciones</h1>
        <p className="integrations-subtitle">Conecta tus cuentas y sincroniza aquí. La generación de rutas usa estos datos automáticamente.</p>

        <section className="integration-card">
          <div className="integration-head">
            <h2>Fitbit</h2>
            <span className={fitbitStatus?.connected ? 'status-chip connected' : 'status-chip'}>
              {fitbitStatus?.connected ? 'Conectado' : 'No conectado'}
            </span>
          </div>
          <p>Ritmo medio: {fitbitStatus?.average_pace_min_per_km ?? 'N/D'} min/km</p>
          <div className="integration-actions">
            {!fitbitStatus?.connected ? (
              <button className="btn-primary" onClick={handleConnectFitbit}>Conectar Fitbit</button>
            ) : (
              <>
                <button className="btn-secondary" onClick={handleSyncFitbit}>Sincronizar</button>
                <button className="btn-danger" onClick={handleDisconnectFitbit}>Desconectar</button>
              </>
            )}
          </div>
        </section>

        <section className="integration-card">
          <div className="integration-head">
            <h2>Strava</h2>
            <span className={stravaStatus?.connected ? 'status-chip connected' : 'status-chip'}>
              {stravaStatus?.connected ? 'Conectado' : 'No conectado'}
            </span>
          </div>
          <p>Ritmo medio: {stravaStatus?.average_pace_min_per_km ?? 'N/D'} min/km</p>
          <div className="integration-actions">
            {!stravaStatus?.connected ? (
              <button className="btn-primary strava" onClick={handleConnectStrava}>Conectar Strava</button>
            ) : (
              <>
                <button className="btn-secondary" onClick={handleSyncStrava}>Sincronizar</button>
                <button className="btn-danger" onClick={handleDisconnectStrava}>Desconectar</button>
              </>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
