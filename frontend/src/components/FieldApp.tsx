import React, { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../services/api';
import type { FieldAssignment } from '../services/api';
import type { AuthUser } from './LoginModal';
import { formatIST } from '../utils/time';
import { Wrench, MapPin, ShieldAlert, CheckCircle, AlertTriangle, Send, RefreshCw, ChevronLeft } from 'lucide-react';

interface FieldAppProps {
  authUser: AuthUser | null;
  onBackToAuthority: () => void;
}

export const FieldApp: React.FC<FieldAppProps> = ({ authUser, onBackToAuthority }) => {
  const [assignments, setAssignments] = useState<FieldAssignment[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [notes, setNotes] = useState('');
  const [isUpdating, setIsUpdating] = useState(false);
  const isFetchingRef = useRef(false);
  const queuedFetchRef = useRef(false);

  const fetchAssignments = useCallback(async (force = false) => {
    if (!authUser) return;
    if (isFetchingRef.current) {
      if (force) queuedFetchRef.current = true;
      return;
    }
    isFetchingRef.current = true;
    try {
      const data = await api.getFieldAssignments();
      setAssignments(data);
      setSelectedId((prev) => (data.length > 0 && prev === null ? data[0].assignment_id : prev));
    } catch (err) {
      console.error(err);
    } finally {
      isFetchingRef.current = false;
      if (queuedFetchRef.current) {
        queuedFetchRef.current = false;
        void fetchAssignments(false);
      }
    }
  }, [authUser]);

  useEffect(() => {
    if (!authUser) return;
    const initialTimer = setTimeout(() => {
      void fetchAssignments();
    }, 0);
    const timer = setInterval(() => {
      if (!document.hidden) {
        void fetchAssignments();
      }
    }, 15000);
    return () => {
      clearTimeout(initialTimer);
      clearInterval(timer);
    };
  }, [authUser, fetchAssignments]);

  const selected = assignments.find(a => a.assignment_id === selectedId);

  const handleStatusUpdate = async (statusChange: string) => {
    if (!selectedId) return;
    setIsUpdating(true);
    const technicianIdentity = authUser?.team_name || authUser?.username || 'Field Technician';
    try {
      const updateNotes = notes || `Status updated to ${statusChange}`;
      await api.submitFieldUpdate(selectedId, statusChange, updateNotes, technicianIdentity);
      setNotes('');
      setAssignments((prev) =>
        prev.map((a) =>
          a.assignment_id === selectedId
            ? {
                ...a,
                status: statusChange,
                updates: [
                  {
                    actor: technicianIdentity,
                    status_change: statusChange,
                    notes: updateNotes,
                    created_at: new Date().toISOString(),
                  },
                  ...a.updates,
                ],
              }
            : a
        )
      );
      void fetchAssignments(true);
    } finally {
      setIsUpdating(false);
    }
  };

  if (!authUser) {
    return (
      <div className="max-w-md mx-auto mt-16 p-6 bg-gradient-to-b from-slate-900/90 to-slate-950/90 border border-slate-800/90 rounded-2xl text-center space-y-3 shadow-xl">
        <Wrench className="w-8 h-8 text-cyan-400 mx-auto" />
        <h2 className="text-sm font-bold text-slate-100">Field Dispatch Portal</h2>
        <p className="text-xs text-slate-400">Sign in with a Field Team account to view and update assigned tickets.</p>
        <button
          onClick={onBackToAuthority}
          className="px-4 py-2 rounded-lg text-xs font-bold bg-slate-800 hover:bg-slate-700 text-cyan-400 border border-slate-700"
        >
          Back to Authority Dashboard
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto h-[calc(100vh-68px)] flex flex-col p-4">
      
      {/* Top Header */}
      <div className="flex items-center justify-between bg-gradient-to-r from-slate-900/95 via-slate-900/90 to-slate-950/95 border border-cyan-500/20 p-3 rounded-2xl mb-3 backdrop-blur-md shadow-lg">
        <button
          onClick={onBackToAuthority}
          className="flex items-center gap-1 text-xs font-bold text-cyan-400 hover:text-cyan-300"
        >
          <ChevronLeft className="w-4 h-4" /> Authority Dashboard
        </button>

        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></div>
          <span className="text-xs font-bold text-slate-100 flex items-center gap-1">
            <Wrench className="w-3.5 h-3.5 text-cyan-400" />
            Field Dispatch Portal
          </span>
        </div>

        <button onClick={() => void fetchAssignments(true)} className="p-1 text-slate-400 hover:text-slate-200">
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {/* Main Content Card */}
      <div className="flex-1 bg-gradient-to-b from-slate-900/90 to-slate-950/90 border border-slate-800/90 rounded-2xl p-4 flex flex-col overflow-hidden shadow-2xl space-y-4">
        
        {/* Ticket Selector Pill */}
        <div className="space-y-1.5">
          <div className="text-[10px] uppercase font-bold text-slate-400">Assigned Maintenance Tickets</div>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
            {assignments.length === 0 ? (
              <div className="text-xs text-slate-500 py-2">No active field tickets assigned.</div>
            ) : (
              assignments.map(a => (
                <button
                  key={a.assignment_id}
                  onClick={() => setSelectedId(a.assignment_id)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap border transition ${
                    a.assignment_id === selectedId
                      ? 'bg-cyan-500/20 text-cyan-300 border-cyan-500'
                      : 'bg-slate-950 text-slate-400 border-slate-800'
                  }`}
                >
                  Ticket #{a.assignment_id} ({a.status})
                </button>
              ))
            )}
          </div>
        </div>

        {selected ? (
          <div className="flex-1 overflow-y-auto space-y-4 pr-1">
            
            {/* Ticket Header details */}
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between text-xs font-bold">
                <span className="text-cyan-400 font-mono">{selected.incident_id}</span>
                <span className="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 border border-rose-500/40 text-[10px] uppercase">
                  {selected.status}
                </span>
              </div>
              <h3 className="text-sm font-extrabold text-slate-100">{selected.incident_title}</h3>

              <div className="grid grid-cols-2 gap-2 text-xs font-mono pt-2 border-t border-slate-800 text-slate-300">
                <div>Score: <span className="font-bold text-rose-400">{selected.evidence_score}/100</span></div>
                <div>Trust: <span className="font-bold text-emerald-400">{selected.data_trust_score}%</span></div>
                <div className="col-span-2 flex items-center gap-1 text-slate-400 text-[11px]">
                  <MapPin className="w-3 h-3 text-cyan-400 shrink-0" />
                  Target: {selected.lat.toFixed(4)}, {selected.lng.toFixed(4)}
                </div>
              </div>
            </div>

            {/* Field Status Action Buttons */}
            <div className="space-y-2">
              <label className="text-xs font-bold text-slate-200">Update Field Status</label>
              <div className="grid grid-cols-2 gap-2">
                <button
                  disabled={isUpdating}
                  onClick={() => handleStatusUpdate('INVESTIGATING')}
                  className="py-2 px-3 rounded-xl bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-300 font-bold text-xs transition flex items-center justify-center gap-1.5"
                >
                  <AlertTriangle className="w-3.5 h-3.5" /> Investigating On-site
                </button>

                <button
                  disabled={isUpdating}
                  onClick={() => handleStatusUpdate('CONFIRMED')}
                  className="py-2 px-3 rounded-xl bg-rose-500/20 hover:bg-rose-500/30 border border-rose-500/40 text-rose-300 font-bold text-xs transition flex items-center justify-center gap-1.5"
                >
                  <ShieldAlert className="w-3.5 h-3.5" /> Report Leak / Break Finding
                </button>

                <button
                  disabled={isUpdating}
                  onClick={() => handleStatusUpdate('NO_ISSUE_FOUND')}
                  className="py-2 px-3 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 font-bold text-xs transition"
                >
                  No Issue Found
                </button>

                <button
                  disabled={isUpdating}
                  onClick={() => handleStatusUpdate('RESOLVED')}
                  className="py-2 px-3 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 text-emerald-300 font-bold text-xs transition flex items-center justify-center gap-1.5"
                >
                  <CheckCircle className="w-3.5 h-3.5" /> Mark Resolved
                </button>
              </div>
            </div>

            {/* Field Notes Input */}
            <div className="space-y-2">
              <label className="text-xs font-bold text-slate-200">Field Notes / Audit Log</label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g. Located 4-inch main line burst at corner..."
                  className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-400"
                />
                <button
                  disabled={isUpdating || !notes.trim()}
                  onClick={() => handleStatusUpdate(selected.status)}
                  className="px-3 py-2 rounded-xl bg-cyan-500 text-slate-950 font-bold text-xs transition flex items-center gap-1 disabled:opacity-50"
                >
                  <Send className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Audit Updates History */}
            <div className="space-y-2 pt-2 border-t border-slate-800">
              <div className="text-[10px] uppercase font-bold text-slate-400">Activity History Log</div>
              <div className="space-y-1.5">
                {selected.updates.map((u, idx) => (
                  <div key={idx} className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/80 text-xs space-y-0.5">
                    <div className="flex justify-between font-mono text-[10px] text-slate-400">
                      <span className="font-bold text-cyan-400">{u.actor}</span>
                      <span>{formatIST(u.created_at)} IST</span>
                    </div>
                    <p className="text-slate-200 text-[11px]">{u.notes}</p>
                  </div>
                ))}
              </div>
            </div>

          </div>
        ) : (
          <div className="flex-1 flex items-center justify-center text-slate-500 text-xs">
            Select a ticket above to inspect field actions.
          </div>
        )}

      </div>
    </div>
  );
};
