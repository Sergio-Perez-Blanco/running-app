import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './Map.css';

interface MapProps {
  center?: [number, number];
  zoom?: number;
  route?: { lat: number; lng: number }[];
  onMapClick?: (lat: number, lng: number) => void;
}

export function Map({ 
  center = [40.416775, -3.703790], 
  zoom = 13, 
  route,
  onMapClick 
}: MapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const routeLayerRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!mapRef.current || mapInstanceRef.current) return;

    const map = L.map(mapRef.current).setView(center, zoom);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    mapInstanceRef.current = map;

    if (onMapClick) {
      map.on('click', (e: L.LeafletMouseEvent) => {
        onMapClick(e.latlng.lat, e.latlng.lng);
      });
    }

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (routeLayerRef.current) {
      map.removeLayer(routeLayerRef.current);
      routeLayerRef.current = null;
    }

    if (route && route.length > 0) {
      const latLngs: L.LatLngExpression[] = route.map(p => [p.lat, p.lng]);
      
      const polyline = L.polyline(latLngs, {
        color: '#22c55e',
        weight: 4,
        opacity: 0.8
      });

      const routeGroup = L.layerGroup();
      polyline.addTo(routeGroup);

      if (latLngs.length > 0) {
        L.circleMarker(latLngs[0] as L.LatLngExpression, {
          radius: 8,
          fillColor: '#22c55e',
          color: '#fff',
          weight: 2,
          fillOpacity: 1
        }).addTo(routeGroup);

        L.circleMarker(latLngs[latLngs.length - 1] as L.LatLngExpression, {
          radius: 8,
          fillColor: '#ef4444',
          color: '#fff',
          weight: 2,
          fillOpacity: 1
        }).addTo(routeGroup);
      }

      routeGroup.addTo(map);
      routeLayerRef.current = routeGroup;

      const bounds = L.latLngBounds(latLngs);
      map.fitBounds(bounds, { padding: [50, 50] });
    }
  }, [route, center, zoom]);

  return <div ref={mapRef} className="map-container" />;
}
