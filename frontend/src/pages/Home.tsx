import { Link } from 'react-router-dom';
import { Map } from '../components/Map';
import './Home.css';

export function Home() {
  return (
    <div className="home">
      <div className="hero">
        <h1>Descubre nuevas rutas para correr</h1>
        <p>Genera rutas personalizadas, guárdalas y llévatelas a tu Garmin o Strava</p>
        <div className="hero-buttons">
          <Link to="/generator" className="btn-hero">
            Generar Rutas
          </Link>
          <Link to="/saved" className="btn-hero-secondary">
            Mis Rutas
          </Link>
        </div>
      </div>
      
      <div className="features">
        <div className="feature-card">
          <h3>🎯</h3>
          <h4>Rutas Personalizadas</h4>
          <p>Elige distancia y dificultad</p>
        </div>
        <div className="feature-card">
          <h3>📍</h3>
          <h4>Visualiza en Mapa</h4>
          <p>Verifica el recorrido antes de salir</p>
        </div>
        <div className="feature-card">
          <h3>💾</h3>
          <h4>Guarda tus Favoritas</h4>
          <p>Accede a ellas cuando quieras</p>
        </div>
        <div className="feature-card">
          <h3>📤</h3>
          <h4>Exporta a GPX</h4>
          <p>Compatible con Garmin y Strava</p>
        </div>
      </div>

      <div className="home-map">
        <h2>Explora tu zona</h2>
        <Map center={[40.416775, -3.703790]} zoom={4} />
      </div>
    </div>
  );
}
