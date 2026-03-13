import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../AuthContext';
import { fitbitApi } from '../api';
import './AuthForms.css';

export function FitbitCallback() {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('Conectando con Fitbit...');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const finishOAuth = async () => {
      const params = new URLSearchParams(window.location.search);
      const code = params.get('code');
      const oauthError = params.get('error');

      if (oauthError) {
        setError('Fitbit canceló o rechazó la autorización.');
        setLoading(false);
        return;
      }

      if (!code) {
        setError('No se recibió el código de autorización de Fitbit.');
        setLoading(false);
        return;
      }

      if (!isAuthenticated) {
        setError('Debes iniciar sesión antes de enlazar Fitbit.');
        setLoading(false);
        return;
      }

      try {
        const redirectUri = `${window.location.origin}/fitbit/callback`;
        await fitbitApi.completeCallback(code, redirectUri);
        setMessage('Cuenta Fitbit conectada correctamente.');
        setTimeout(() => {
          navigate('/integrations?fitbit=connected', { replace: true });
        }, 800);
      } catch {
        setError('No se pudo completar la conexión con Fitbit.');
      } finally {
        setLoading(false);
      }
    };

    finishOAuth();
  }, [isAuthenticated, navigate]);

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1>Fitbit</h1>
        {loading && <p>{message}</p>}
        {!loading && !error && <p>{message}</p>}
        {error && <div className="error-message">{error}</div>}
        <p className="auth-switch">
          <Link to="/integrations">Volver al perfil</Link>
        </p>
      </div>
    </div>
  );
}
