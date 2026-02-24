'use client';
import { MapContainer, TileLayer, Polyline, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useEffect, useState } from 'react';

// --- Icon Fixes ---
const MARKER_ICON = 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png';
const MARKER_ICON_2X = 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png';
const MARKER_SHADOW = 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png';

L.Icon.Default.mergeOptions({
  iconUrl: MARKER_ICON,
  iconRetinaUrl: MARKER_ICON_2X,
  shadowUrl: MARKER_SHADOW,
});

const depotIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-black.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41]
});

// Palette for different vehicles
const VEHICLE_COLORS = [
  '#2563eb', // Blue
  '#dc2626', // Red
  '#16a34a', // Green
  '#d97706', // Orange
  '#9333ea', // Purple
];

export interface RoutePoint {
  lat: number;
  lng: number;
  name?: string;
  traffic?: number;
}

interface MapProps {
  routePoints: RoutePoint[]; // All stops
  vehicleRoutes?: number[][]; // Indices e.g. [[0, 2, 5, 0], [0, 1, 3, 0]]
}

const RecenterAutomatically = ({ points }: { points: RoutePoint[] }) => {
  const map = useMap();
  useEffect(() => {
    if (points.length > 0) {
      const bounds = L.latLngBounds(points.map(p => [p.lat, p.lng]));
      map.fitBounds(bounds, { padding: [50, 50] });
    }
  }, [points, map]);
  return null;
};

// Sub-component to fetch and draw ONE vehicle's path
const VehiclePath = ({ stops, color }: { stops: RoutePoint[], color: string }) => {
  const [path, setPath] = useState<L.LatLngExpression[]>([]);

  useEffect(() => {
    if (stops.length < 2) return;

    const fetchRoute = async () => {
      const coordString = stops.map(p => `${p.lng},${p.lat}`).join(';');
      try {
        const res = await fetch(`https://router.project-osrm.org/route/v1/driving/${coordString}?overview=full&geometries=geojson`);
        const data = await res.json();
        if (data.routes?.[0]) {
          setPath(data.routes[0].geometry.coordinates.map((c: number[]) => [c[1], c[0]]));
        }
      } catch (e) {
        console.error(e);
        setPath(stops.map(p => [p.lat, p.lng])); // Fallback straight line
      }
    };
    fetchRoute();
  }, [stops]);

  return <Polyline positions={path} pathOptions={{ color, weight: 5, opacity: 0.8 }} />;
};

export default function Map({ routePoints, vehicleRoutes }: MapProps) {
  const defaultCenter: L.LatLngExpression = [51.4545, -2.5879];

  // If backend hasn't returned specific routes yet, treat all points as one route (legacy mode)
  // Ensure we handle undefined vehicleRoutes gracefully
  const routesToRender = vehicleRoutes && vehicleRoutes.length > 0
    ? vehicleRoutes
    : (routePoints.length > 0 ? [routePoints.map((_, i) => i)] : []);

  // Safe check for points
  if (!routePoints || routePoints.length === 0) {
     // Render empty map or loading state? For now just empty map centered on default
  }

  return (
    <MapContainer center={defaultCenter} zoom={12} style={{ height: '100%', width: '100%', borderRadius: '0.75rem' }}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      {/* AUTO RECENTER COMPONENT */}
      <RecenterAutomatically points={routePoints} />

      {/* Render a Path for each Vehicle */}
      {routesToRender.map((routeIndices, vIdx) => {
        // Map indices to actual coordinate objects
        const vehicleStops = routeIndices.map(i => routePoints[i]).filter(Boolean);
        return (
          <VehiclePath 
            key={vIdx} 
            stops={vehicleStops} 
            color={VEHICLE_COLORS[vIdx % VEHICLE_COLORS.length]} 
          />
        );
      })}
      
      {/* Render Markers */}
      {routePoints.map((point, idx) => (
        <Marker 
          key={idx} 
          position={[point.lat, point.lng]} 
          icon={idx === 0 ? depotIcon : new L.Icon.Default()} 
        >
          <Popup>
            <div className="font-sans">
              <strong>{idx === 0 ? '🏭 DEPOT' : `📍 Stop #${idx}`}</strong>
              <p className="text-xs m-0">{point.name}</p>
              {point.traffic && <p className="text-xs m-0 text-blue-600">Vol: {point.traffic}</p>}
            </div>
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}
