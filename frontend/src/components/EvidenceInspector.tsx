import React, { useState } from 'react';
import type { Incident } from '../services/api';
import { ShieldCheck, CheckCircle2, UserPlus, MapPin, Zap, Info, Check } from 'lucide-react';

interface EvidenceInspectorProps {
  incident: Incident | null;
  onVerify: (id: string) => void;
  onAssign: (id: string, teamName: string) => void;
}

export const EvidenceInspector: React.FC<EvidenceInspectorProps> = ({
  incident,
  onVerify,
  onAssign
}) => {
  const [teamName, setTeamName] = useState('Rapid Response Team Alpha');

  if (!incident) {
    return (
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl backdrop-blur-md p-6 flex flex-col items-center justify-center h-full text-center text-slate-500 space-y-3">
        <div className="w-12 h-12 rounded-2xl bg-slate-800/80 border border-slate-700 flex items-center justify-center text-slate-400">
          <Info className="w-6 h-6" />
        </div>
        <div>
          <h3 className="text-sm font-extrabold text-slate-300">No Incident Selected</h3>
          <p className="text-xs text-slate-400 mt-1 max-w-xs">
            Select an active fused incident from the map or feed to inspect explainable evidence breakdown.
          </p>
        </div>
      </div>
    );
  }

  const isVerified = incident.status === 'VERIFIED' || incident.status === 'ASSIGNED' || incident.status === 'RESOLVED';
  const isAssigned = incident.status === 'ASSIGNED' || incident.status === 'RESOLVED';

  // Calculate sum of all visible evidence sub-scores
  const visibleSum = incident.evidences.reduce((acc, ev) => acc + ev.contribution_points, 0);
  const roundedSum = Math.round(visibleSum * 10) / 10;
  const isMathMatched = Math.abs(roundedSum - incident.evidence_score) < 0.2;

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-2xl backdrop-blur-md flex flex-col h-full overflow-hidden shadow-xl">
      
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-950/60 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs font-bold text-cyan-400">{incident.id}</span>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-300 border border-rose-500/40 uppercase">
              {incident.status}
            </span>
          </div>
          <h3 className="text-sm font-extrabold text-slate-100 mt-1">{incident.title}</h3>
        </div>

        <div className="text-right">
          <div className="text-[10px] uppercase font-bold text-slate-400">Evidence Score</div>
          <div className="text-lg font-mono font-extrabold text-rose-400">{incident.evidence_score} <span className="text-xs text-slate-500">/100</span></div>
        </div>
      </div>

      {/* Content Scrollable */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        
        {/* Geographic Coordinates & Data Trust Badge */}
        <div className="grid grid-cols-2 gap-3">
          <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 flex items-center gap-2.5">
            <MapPin className="w-4 h-4 text-cyan-400 shrink-0" />
            <div>
              <div className="text-[10px] uppercase text-slate-400 font-semibold">Center Coordinates</div>
              <div className="text-xs font-mono font-bold text-slate-200">{incident.lat.toFixed(4)}, {incident.lng.toFixed(4)}</div>
            </div>
          </div>

          <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 flex items-center gap-2.5">
            <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
            <div>
              <div className="text-[10px] uppercase text-slate-400 font-semibold">Data Trust Score</div>
              <div className="text-xs font-mono font-bold text-emerald-400">{incident.data_trust_score}% (HIGH)</div>
            </div>
          </div>
        </div>

        {/* Technically Honest Architecture Disclaimer */}
        <div className="p-2.5 rounded-xl bg-slate-950/80 border border-cyan-500/30 text-[11px] text-slate-300 space-y-1">
          <div className="font-bold text-cyan-400 flex items-center gap-1.5 text-xs">
            <Zap className="w-3.5 h-3.5" /> Deterministic Incident Fusion Engine
          </div>
          <p className="text-slate-400 leading-tight">
            AI/NLP parses unstructured citizen text. Correlation scoring is performed by a 100% deterministic spatial-temporal engine.
          </p>
          <p className="text-emerald-400/90 text-[10px] font-semibold">
            "The Data Trust Layer reduces the risk of unreliable sensor data contributing to false alerts."
          </p>
        </div>

        {/* Explainable Evidence Breakdown List with Mathematical Sum Verification */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between text-xs font-bold text-slate-300 border-b border-slate-800 pb-1.5">
            <span className="flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5 text-cyan-400" />
              Evidence Score Math Breakdown
            </span>
            <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded border ${isMathMatched ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' : 'bg-rose-500/20 text-rose-300 border-rose-500/40'}`}>
              Sum: {roundedSum} / 100 {isMathMatched ? '✓ MATCHE D' : 'Mismatch'}
            </span>
          </div>

          <div className="space-y-2">
            {incident.evidences.map((ev, idx) => {
              const maxPoints = 
                ev.signal_type === 'GEOGRAPHIC' ? 25 :
                ev.signal_type === 'TEMPORAL' ? 20 :
                ev.signal_type === 'SYMPTOM' ? 20 :
                ev.signal_type === 'TELEMETRY' ? 20 : 15;

              const pct = Math.min(100, (ev.contribution_points / maxPoints) * 100);

              return (
                <div key={idx} className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 space-y-1.5">
                  <div className="flex justify-between items-center text-xs">
                    <span className="font-bold text-slate-200 flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                      {ev.signal_type} CORRELATION
                    </span>
                    <span className="font-mono font-bold text-cyan-300">+{ev.contribution_points} / {maxPoints} pts</span>
                  </div>

                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-cyan-500 rounded-full transition-all duration-500"
                      style={{ width: `${pct}%` }}
                    ></div>
                  </div>

                  <p className="text-[11px] text-slate-400 leading-tight pt-0.5">{ev.description}</p>
                </div>
              );
            })}
          </div>
        </div>

        {/* HUMAN VERIFICATION WORKFLOW ACTION BAR */}
        <div className="p-4 rounded-xl bg-slate-950 border border-cyan-500/30 space-y-3 shadow-lg">
          <div className="flex items-center justify-between text-xs font-bold text-slate-200 border-b border-slate-800 pb-2">
            <span className="flex items-center gap-1.5 text-cyan-400">
              <CheckCircle2 className="w-4 h-4" />
              Human Verification & Field Dispatch
            </span>
            <span className="text-[10px] font-mono text-slate-400 uppercase">Enforced State Transition</span>
          </div>

          {!isVerified ? (
            <button
              onClick={() => onVerify(incident.id)}
              className="w-full py-2.5 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-slate-950 font-extrabold text-xs shadow-lg shadow-amber-500/20 transition flex items-center justify-center gap-2"
            >
              <CheckCircle2 className="w-4 h-4" />
              Human Operator: Verify Anomaly (AI_DETECTED ➔ VERIFIED)
            </button>
          ) : (
            <div className="flex items-center gap-2 p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold">
              <Check className="w-4 h-4 shrink-0" />
              Incident Verified by Operator (Status: {incident.status})
            </div>
          )}

          {isVerified && !isAssigned && (
            <div className="space-y-2 pt-1 border-t border-slate-800">
              <label className="text-[10px] uppercase font-bold text-slate-400">Field Maintenance Team</label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={teamName}
                  onChange={(e) => setTeamName(e.target.value)}
                  className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-cyan-400"
                />
                <button
                  onClick={() => onAssign(incident.id, teamName)}
                  className="px-4 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-extrabold text-xs transition shrink-0 flex items-center gap-1"
                >
                  <UserPlus className="w-3.5 h-3.5" /> Dispatch (VERIFIED ➔ ASSIGNED)
                </button>
              </div>
            </div>
          )}

          {isAssigned && (
            <div className="p-2.5 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 text-xs space-y-1">
              <div className="font-bold flex items-center justify-between">
                <span>Dispatched: {incident.assignments[0]?.team_name || 'Team Alpha'}</span>
                <span className="font-mono text-[10px] text-cyan-400">STATUS: ASSIGNED</span>
              </div>
              <p className="text-[11px] text-slate-400">Field ticket active. Mobile technicians can update status on Field App view.</p>
            </div>
          )}

        </div>

      </div>
    </div>
  );
};
