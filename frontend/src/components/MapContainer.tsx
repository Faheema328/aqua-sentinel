import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import type { SensorData, Incident, Complaint } from '../services/api';

interface MapContainerProps {
  sensors: SensorData[];
  incidents: Incident[];
  complaints: Complaint[];
  selectedIncidentId: string | null;
  onSelectIncident: (id: string) => void;
}

export const MapContainer: React.FC<MapContainerProps> = ({
  sensors,
  incidents,
  complaints,
  selectedIncidentId,
  onSelectIncident
}) => {
  const mapRef = useRef<HTMLDivElement>(null);
  const leafletMap = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  // Initialize Map centered on Padappai / Vanchuvancherry (Dhaanish Chennai College Corridor)
  useEffect(() => {
    if (!mapRef.current || leafletMap.current) return;

    const map = L.map(mapRef.current, {
      center: [12.8794, 80.0526],
      zoom: 14,
      zoomControl: true,
      attributionControl: true
    });

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);

    const layerGroup = L.layerGroup().addTo(map);
    layerGroupRef.current = layerGroup;
    leafletMap.current = map;

    return () => {
      map.remove();
      leafletMap.current = null;
    };
  }, []);

  // Update Layers when props change
  useEffect(() => {
    if (!leafletMap.current || !layerGroupRef.current) return;
    const layerGroup = layerGroupRef.current;
    layerGroup.clearLayers();

    // 1. Draw Administrative Zone Overlays (Chennai Corridor)
    const zones = [
      { name: "Padappai - Vanchuvancherry Corridor (Zone A - Dhaanish Area)", lat: 12.8794, lng: 80.0526, radius: 900, color: "#06b6d4" },
      { name: "Tambaram West Sector (Zone B)", lat: 12.9229, lng: 80.1174, radius: 1000, color: "#3b82f6" },
      { name: "Oragadam Industrial Water Belt (Zone C)", lat: 12.8342, lng: 79.9482, radius: 1100, color: "#8b5cf6" }
    ];

    zones.forEach(z => {
      L.circle([z.lat, z.lng], {
        radius: z.radius,
        color: z.color,
        weight: 1.5,
        dashArray: '4, 8',
        fillColor: z.color,
        fillOpacity: 0.05
      }).addTo(layerGroup).bindTooltip(z.name, { permanent: false, direction: 'top' });
    });

    // 2. Draw Sensor Nodes (Clearly labeled Prototype Simulation Data)
    sensors.forEach(sensor => {
      const isAnomaly = sensor.is_anomaly || (sensor.current_pressure !== null && sensor.current_pressure < 40.0);
      const color = isAnomaly ? '#ef4444' : '#10b981';
      
      const customHtml = `
        <div class="relative flex items-center justify-center">
          ${isAnomaly ? `<div class="absolute w-12 h-12 rounded-full pulse-halo-anomaly bg-rose-500/40"></div>` : ''}
          <div class="w-7 h-7 rounded-full bg-slate-900 border-2 flex items-center justify-center shadow-lg text-[10px] font-bold text-slate-100" style="border-color: ${color}">
            ⚡
          </div>
          <div class="absolute -bottom-5 px-1.5 py-0.5 rounded bg-slate-900/90 border border-slate-700 text-[10px] font-mono font-bold whitespace-nowrap text-slate-200">
            ${sensor.current_pressure !== null ? `${sensor.current_pressure} PSI` : 'OFFLINE'}
          </div>
        </div>
      `;

      const icon = L.divIcon({
        html: customHtml,
        className: 'custom-sensor-icon',
        iconSize: [28, 28],
        iconAnchor: [14, 14]
      });

      const marker = L.marker([sensor.lat, sensor.lng], { icon }).addTo(layerGroup);
      
      marker.bindPopup(`
        <div class="p-2 space-y-1 text-xs">
          <div class="font-bold text-slate-100 flex items-center justify-between border-b border-slate-700 pb-1">
            <span>${sensor.name}</span>
            <span class="px-1.5 py-0.5 rounded ${isAnomaly ? 'bg-rose-500/20 text-rose-300' : 'bg-emerald-500/20 text-emerald-300'} font-mono text-[10px]">
              ${isAnomaly ? 'ANOMALY DETECTED' : 'NORMAL'}
            </span>
          </div>
          <div class="text-[9px] font-bold text-amber-400 uppercase tracking-wider">Prototype Simulation Data</div>
          <div class="grid grid-cols-2 gap-2 text-slate-300 font-mono py-1">
            <div>Pressure: <span class="font-bold text-cyan-400">${sensor.current_pressure} PSI</span></div>
            <div>Flow Rate: <span class="font-bold text-cyan-400">${sensor.current_flow} LPM</span></div>
            <div>Data Trust: <span class="font-bold text-emerald-400">${sensor.data_trust.score_pct}%</span></div>
            <div>Status: <span class="font-bold text-slate-200">${sensor.data_trust.status}</span></div>
          </div>
        </div>
      `);
    });

    // 3. Draw Citizen Complaints
    complaints.forEach(c => {
      let color = '#f59e0b';
      if (c.symptom === 'NO_WATER') color = '#ef4444';
      if (c.symptom === 'CONTAMINATION') color = '#a855f7';

      const circle = L.circleMarker([c.lat, c.lng], {
        radius: 6,
        fillColor: color,
        color: '#0f172a',
        weight: 1.5,
        opacity: 0.9,
        fillOpacity: 0.8
      }).addTo(layerGroup);

      circle.bindPopup(`
        <div class="p-2 space-y-1 text-xs max-w-xs">
          <div class="font-bold text-slate-100 border-b border-slate-700 pb-1 flex items-center justify-between">
            <span>Citizen Signal #${c.id}</span>
            <span class="px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono text-[10px]">${c.symptom}</span>
          </div>
          <p class="text-slate-300 italic">"${c.original_text}"</p>
          <div class="text-[10px] text-slate-400 font-mono">Scope: ${c.scope} | Time: ${c.time_clue}</div>
        </div>
      `);
    });

    // 4. Draw Fused Incidents
    incidents.forEach(inc => {
      const isSelected = inc.id === selectedIncidentId;
      const html = `
        <div class="relative cursor-pointer transition-transform transform hover:scale-110">
          <div class="absolute -inset-2 rounded-full bg-rose-500/30 animate-ping"></div>
          <div class="px-3 py-1.5 rounded-xl bg-slate-950 border-2 ${isSelected ? 'border-cyan-400 shadow-[0_0_20px_rgba(34,211,238,0.6)]' : 'border-rose-500'} flex items-center gap-1.5 shadow-2xl">
            <span class="w-2.5 h-2.5 rounded-full bg-rose-500 animate-pulse"></span>
            <div class="flex flex-col">
              <span class="text-[10px] font-extrabold text-slate-100 tracking-tight leading-none">${inc.id}</span>
              <span class="text-[9px] font-mono font-bold text-cyan-400 leading-none mt-0.5">SCORE: ${inc.evidence_score}/100</span>
            </div>
          </div>
        </div>
      `;

      const icon = L.divIcon({
        html,
        className: 'custom-incident-icon',
        iconSize: [120, 36],
        iconAnchor: [60, 18]
      });

      const marker = L.marker([inc.lat, inc.lng], { icon }).addTo(layerGroup);
      marker.on('click', () => onSelectIncident(inc.id));
    });

  }, [sensors, incidents, complaints, selectedIncidentId, onSelectIncident]);

  return (
    <div className="relative w-full h-full min-h-[450px] rounded-2xl overflow-hidden border border-slate-800 shadow-2xl">
      <div ref={mapRef} className="w-full h-full" />
      
      {/* Map Legend & Prototype Context Overlay */}
      <div className="absolute top-4 left-4 z-[400] bg-slate-950/90 backdrop-blur-md px-3 py-1.5 rounded-xl border border-cyan-500/40 text-xs shadow-xl flex items-center gap-2">
        <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse"></span>
        <span className="font-bold text-slate-200">Grid Context: Dhaanish Chennai Engineering Corridor (Padappai/Tambaram)</span>
        <span className="text-[9px] font-bold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/30 uppercase">Prototype Simulation Data</span>
      </div>

      <div className="absolute bottom-10 left-4 z-[400] bg-slate-950/90 backdrop-blur-md p-3 rounded-xl border border-slate-800 text-xs shadow-xl space-y-1.5 max-h-[180px] overflow-y-auto max-w-[calc(100%-2rem)]">
        <div className="font-bold text-slate-300 uppercase tracking-wider text-[10px] border-b border-slate-800 pb-1 sticky top-0 bg-slate-950/90 z-10">
          Map Intelligence Legend
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3 h-3 rounded-full bg-emerald-500 inline-block"></span>
          <span>Sensor Node (Normal Pressure)</span>
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3 h-3 rounded-full bg-rose-500 animate-ping inline-block"></span>
          <span>Sensor Anomaly / Low PSI</span>
        </div>
        <div className="flex items-center gap-2 text-slate-300">
          <span className="w-3.5 h-3.5 rounded bg-rose-500 border border-slate-900 inline-block"></span>
          <span className="font-bold text-rose-300">Fused Early Warning Incident</span>
        </div>
        <div className="flex items-center gap-2 text-slate-400 text-[11px]">
          <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block"></span>
          <span>Citizen Complaint Pin</span>
        </div>
      </div>
    </div>
  );
};
