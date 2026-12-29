import React, { useState } from 'react';
import type { Incident, Complaint } from '../services/api';
import { formatIST } from '../utils/time';
import { AlertTriangle, MessageSquare, Radio, ShieldCheck, ChevronRight } from 'lucide-react';

interface SignalFeedProps {
  incidents: Incident[];
  complaints: Complaint[];
  selectedIncidentId: string | null;
  onSelectIncident: (id: string) => void;
  onOpenCitizenModal: () => void;
}

export const SignalFeed: React.FC<SignalFeedProps> = ({
  incidents,
  complaints,
  selectedIncidentId,
  onSelectIncident,
  onOpenCitizenModal
}) => {
  const [activeTab, setActiveTab] = useState<'INCIDENTS' | 'SIGNALS'>('INCIDENTS');

  return (
    <div className="bg-gradient-to-b from-slate-900/90 to-slate-950/90 border border-slate-800/90 rounded-2xl backdrop-blur-md flex flex-col h-full overflow-hidden shadow-xl">
      
      {/* Feed Header Tabs */}
      <div className="p-3 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
        <div className="flex items-center gap-1.5 p-1 rounded-xl bg-slate-900 border border-slate-800">
          <button
            onClick={() => setActiveTab('INCIDENTS')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
              activeTab === 'INCIDENTS'
                ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40 shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <AlertTriangle className="w-3.5 h-3.5" />
            Fused Alerts ({incidents.length})
          </button>
          <button
            onClick={() => setActiveTab('SIGNALS')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
              activeTab === 'SIGNALS'
                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Radio className="w-3.5 h-3.5" />
            Signal Stream ({complaints.length})
          </button>
        </div>

        <button
          onClick={onOpenCitizenModal}
          className="text-[11px] font-bold text-cyan-400 hover:text-cyan-300 underline underline-offset-2 flex items-center gap-1"
        >
          + Submit Signal
        </button>
      </div>

      {/* Feed Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
        {activeTab === 'INCIDENTS' ? (
          incidents.length === 0 ? (
            <div className="p-5 text-center text-slate-400 space-y-3 bg-slate-950/50 border border-slate-800/80 rounded-xl">
              <ShieldCheck className="w-9 h-9 mx-auto text-cyan-400 stroke-[1.5]" />
              <div className="space-y-1">
                <span className="inline-block px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/15 text-amber-300 border border-amber-500/30 uppercase tracking-wider">
                  Simulated Demo Data
                </span>
                <p className="text-xs font-semibold text-slate-200">No active incidents detected.</p>
                <p className="text-[11px] text-slate-400 leading-relaxed">
                  Click <strong className="text-cyan-400">Launch Demo</strong> in the header to simulate a pipe burst, inspect explainable evidence, verify as Authority, and dispatch a Field Team.
                </p>
              </div>
            </div>
          ) : (
            incidents.map(inc => {
              const isSelected = inc.id === selectedIncidentId;
              const statusColor = 
                inc.status === 'VERIFIED' ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' :
                inc.status === 'ASSIGNED' ? 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40' :
                'bg-rose-500/20 text-rose-300 border-rose-500/40';

              return (
                <div
                  key={inc.id}
                  onClick={() => onSelectIncident(inc.id)}
                  className={`p-3.5 rounded-xl border transition-all duration-200 cursor-pointer relative overflow-hidden hover:-translate-y-0.5 ${
                    isSelected
                      ? 'bg-slate-800/90 border-cyan-500 shadow-[0_0_20px_rgba(6,182,212,0.2)]'
                      : 'bg-slate-950/60 border-slate-800 hover:border-slate-700 hover:bg-slate-900/60'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-slate-400">{inc.id}</span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold border uppercase tracking-wider ${statusColor}`}>
                          {inc.status}
                        </span>
                      </div>
                      <h4 className="text-xs font-extrabold text-slate-100 mt-1">{inc.title}</h4>
                    </div>

                    <ChevronRight className={`w-4 h-4 transition-transform ${isSelected ? 'text-cyan-400 translate-x-1' : 'text-slate-600'}`} />
                  </div>

                  {/* Evidence Score Progress Bar */}
                  <div className="space-y-1 my-2">
                    <div className="flex justify-between text-[10px] font-mono">
                      <span className="text-slate-400">Evidence Score</span>
                      <span className="font-bold text-cyan-400">{inc.evidence_score} / 100</span>
                    </div>
                    <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-cyan-500 to-rose-500 rounded-full transition-all duration-500"
                        style={{ width: `${Math.min(100, inc.evidence_score)}%` }}
                      ></div>
                    </div>
                  </div>

                  <div className="flex items-center justify-between text-[10px] text-slate-400 border-t border-slate-800/80 pt-2 mt-2">
                    <span className="flex items-center gap-1 font-mono text-emerald-400">
                      <ShieldCheck className="w-3 h-3" /> Data Trust: {inc.data_trust_score}%
                    </span>
                    <span className="font-mono">{formatIST(inc.created_at)} IST</span>
                  </div>
                </div>
              );
            })
          )
        ) : (
          complaints.length === 0 ? (
            <div className="p-8 text-center text-slate-500 space-y-2">
              <MessageSquare className="w-10 h-10 mx-auto text-slate-700 stroke-[1.5]" />
              <p className="text-xs font-medium">No citizen complaints logged in current window.</p>
            </div>
          ) : (
            complaints.map(c => {
              const symptomBadge = 
                c.symptom === 'NO_WATER' ? 'bg-rose-500/20 text-rose-300 border-rose-500/40' :
                c.symptom === 'LOW_PRESSURE' ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' :
                'bg-purple-500/20 text-purple-300 border-purple-500/40';

              return (
                <div key={c.id} className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className={`px-2 py-0.5 rounded text-[9px] font-bold border uppercase tracking-wider ${symptomBadge}`}>
                      {c.symptom}
                    </span>
                    <span className="text-[10px] font-mono text-slate-500">
                      {formatIST(c.created_at)} IST
                    </span>
                  </div>

                  <p className="text-xs text-slate-200 leading-snug italic">"{c.original_text}"</p>

                  <div className="flex items-center justify-between text-[10px] text-slate-400 font-mono pt-1">
                    <span>Scope: {c.scope}</span>
                    <span>Zone: {c.zone_id}</span>
                  </div>
                </div>
              );
            })
          )
        )}
      </div>

    </div>
  );
};
