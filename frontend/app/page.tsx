'use client';
import { useState } from 'react';
import DynamicMap from '../components/DynamicMap';

interface TrafficPoint {
  count_point_id: number;
  lat: number;
  lng: number;
  road_name: string;
  road_type: string;
  local_authority_name: string;
  traffic_volume: number;
}

interface RouteResponse {
  routes: { vehicle_id: number; stops: number[]; distance: number }[];
  total_distance: number;
  status: string;
  ai_parsed_intent?: {
    vehicle_count: number;
    constraints: string[];
    locations: string[] | null;
  };
  traffic_data?: TrafficPoint[];
  ai_briefing?: string;
  stops?: { name?: string; traffic?: number }[];
}

export default function Home() {
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [routeData, setRouteData] = useState<RouteResponse | null>(null);

  const handleOptimize = async () => {
    if (!prompt) return;
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/optimize-route', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_prompt: prompt,
        }),
      });

      if (!res.ok) {
        const errBody = await res.text();
        console.error('Backend error:', res.status, errBody);
        throw new Error(`Backend returned ${res.status}`);
      }

      const data: RouteResponse = await res.json();
      console.log('Route Data Received:', data);
      setRouteData(data);
    } catch (error) {
      console.error('Error optimizing route:', error);
      alert('Failed to connect to Backend. Is FastAPI running on port 8000?');
    }
    setLoading(false);
  };

  // Map stop indices to lat/lng from the traffic_data returned by backend
  const routePoints =
    routeData?.routes?.flatMap((r) =>
      r.stops.map((idx) => {
        const point = routeData.traffic_data?.[idx];
        return point
          ? { lat: point.lat, lng: point.lng }
          : { lat: 51.45, lng: -2.58 }; // Bristol fallback
      })
    ) ?? [];

  return (
    <main className='flex h-screen bg-zinc-950 text-zinc-100'>
      {/* LEFT PANEL: Controls */}
      <div className='w-1/3 p-6 flex flex-col gap-6 border-r border-white/10 overflow-y-auto'>
        {/* Chat Input */}
        <div className='flex flex-col gap-4'>
          <label className='text-xs font-semibold text-zinc-400 uppercase tracking-wider'>
            Operational Command
          </label>
          <textarea
            className='w-full h-40 p-4 rounded-xl bg-zinc-900/50 border border-white/10 focus:border-blue-500 focus:outline-none text-sm text-zinc-100 resize-none placeholder:text-zinc-500'
            placeholder='e.g., Plan a delivery route for 3 trucks across Bristol...'
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
          />
          <button
            onClick={handleOptimize}
            disabled={loading}
            className={`w-full py-4 rounded-xl font-bold text-sm tracking-wide transition-all ${
              loading
                ? 'bg-zinc-800 text-zinc-500 cursor-not-allowed'
                : 'bg-blue-600 hover:bg-blue-500 text-white shadow-md shadow-blue-900/20'
            }`}
          >
            {loading ? 'Processing...' : 'OPTIMIZE ROUTE 🚀'}
          </button>
        </div>

        {/* AI Intent Panel */}
        {routeData?.ai_parsed_intent && (
          <div className='p-5 bg-zinc-900/50 rounded-xl border border-white/10'>
            <h3 className='font-bold text-zinc-100 mb-3'>🤖 AI Parsed Intent</h3>
            <div className='space-y-2 text-sm text-zinc-400'>
              <div className='flex justify-between border-b border-zinc-800 pb-2'>
                <span>Vehicles:</span>
                <span className='font-mono text-zinc-100'>{routeData.ai_parsed_intent.vehicle_count}</span>
              </div>
              {routeData.ai_parsed_intent.constraints.length > 0 && (
                <div className='border-b border-zinc-800 pb-2'>
                  <span className='block mb-1'>Constraints:</span>
                  <ul className='list-disc list-inside text-zinc-400'>
                    {routeData.ai_parsed_intent.constraints.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                </div>
              )}
              {routeData.ai_parsed_intent.locations && (
                <div className='pb-2'>
                  <span className='block mb-1'>Locations mentioned:</span>
                  <ul className='list-disc list-inside text-zinc-400'>
                    {routeData.ai_parsed_intent.locations.map((loc, i) => (
                      <li key={i}>{loc}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Results Panel */}
        {routeData && (
          <div className='p-5 bg-zinc-900/50 rounded-xl border border-white/10'>
            <h3 className='font-bold text-green-400 mb-3'>✅ Optimization Complete</h3>
            <div className='space-y-2 text-sm text-zinc-400'>
              <div className='flex justify-between border-b border-zinc-800 pb-2'>
                <span>Status:</span>
                <span className='font-mono text-zinc-100'>{routeData.status}</span>
              </div>
              <div className='flex justify-between border-b border-zinc-800 pb-2'>
                <span>Total Distance:</span>
                <span className='font-mono text-zinc-100'>{routeData.total_distance?.toFixed(0) || '0'} m</span>
              </div>
              <div className='flex justify-between border-b border-zinc-800 pb-2'>
                <span>Routes:</span>
                <span className='font-mono text-zinc-100'>{routeData.routes?.length || 0}</span>
              </div>
              {routeData.routes?.map((r) => (
                <div key={r.vehicle_id} className='text-xs text-zinc-500 pt-1'>
                  🚚 Vehicle {r.vehicle_id}: stops [{r.stops.join(' → ')}] — {r.distance} m
                </div>
              ))}
              {/* Smart Insight for Idle Vehicles */}
              {routeData.routes && routeData.routes.some((r: any) => r.stops.length <= 2) && (
                <div className="mt-4 p-3 bg-blue-950/30 border border-blue-900/50 rounded-lg flex items-start gap-3">
                  <span className="text-blue-400 text-lg">💡</span>
                  <p className="text-xs text-blue-300/80 italic leading-relaxed">
                    <strong className="text-blue-400 font-semibold not-italic">Smart Routing Insight: </strong>
                    Unused vehicles indicate that additional vehicles do not improve route efficiency.
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* AI Driver Briefing Panel */}
        {routeData?.ai_briefing && (
          <div className='p-5 bg-blue-950/30 rounded-xl border border-blue-900/50'>
            <h3 className='font-bold text-zinc-100 mb-2 flex items-center gap-2'>
              📢 AI Driver Briefing
            </h3>
            <p className='text-sm text-zinc-400 italic leading-relaxed'>
              "{routeData.ai_briefing}"
            </p>
          </div>
        )}

        {/* Traffic Data Panel */}
        {routeData?.traffic_data && routeData.traffic_data.length > 0 && (
          <div className='p-5 bg-zinc-900/50 rounded-xl border border-white/10'>
            <h3 className='font-bold text-amber-400 mb-3'>📊 Traffic Data (CSV)</h3>
            <div className='space-y-1 text-xs text-zinc-400 max-h-48 overflow-y-auto'>
              {routeData.traffic_data.map((p, i) => (
                <div key={p.count_point_id} className='flex justify-between border-b border-zinc-800 pb-1'>
                  <span className='truncate max-w-[60%]'>
                    {i}. {p.road_name} ({p.road_type})
                  </span>
                  <span className='font-mono text-amber-300'>{p.traffic_volume} veh/hr</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Traffic Data (CSV) Panel - from stops */}
        {routeData && routeData.stops && (
          <div className='mt-4 p-5 bg-zinc-900/50 rounded-xl border border-white/10 animate-in fade-in slide-in-from-bottom-5'>
            <h3 className='font-bold text-yellow-500 mb-3 flex items-center gap-2'>
              📊 Traffic Data (CSV)
            </h3>
            <div className='space-y-3 text-sm text-zinc-400 max-h-48 overflow-y-auto pr-2 scrollbar-thin scrollbar-thumb-zinc-700'>
              {routeData.stops.map((stop: any, idx: number) => (
                <div key={idx} className='flex justify-between border-b border-zinc-800 pb-2'>
                  <span>{idx}. {stop.name || 'Unknown Road'}</span>
                  <span className='font-mono text-yellow-500 font-semibold'>
                    {stop.traffic || 0} veh/hr
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* RIGHT PANEL: Map */}
      <div className='w-2/3 h-full relative bg-zinc-950'>
        <DynamicMap routePoints={routePoints} vehicleRoutes={routeData?.routes?.map(r => r.stops)} />
      </div>
    </main>
  );
}
