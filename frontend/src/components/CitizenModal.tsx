import React, { useState } from 'react';
import { X, Send, Sparkles, MapPin } from 'lucide-react';

interface CitizenModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (text: string, lat: number, lng: number, zoneId: string) => Promise<void>;
}

export const CitizenModal: React.FC<CitizenModalProps> = ({
  isOpen,
  onClose,
  onSubmit
}) => {
  const [text, setText] = useState('');
  const [lat, setLat] = useState(12.8794);
  const [lng, setLng] = useState(80.0526);
  const [zoneId, setZoneId] = useState('ZONE_A');
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isOpen) return null;

  const sampleTexts = [
    "Water hasn't come since morning near Dhaanish College Road and the whole street is affected.",
    "Pressure is extremely low at Vanchuvancherry junction. Taps are barely trickling.",
    "Discolored brown dirty water coming out of our kitchen taps near Padappai since yesterday.",
    "Burst pipe leaking water rapidly on Tambaram main road."
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    setIsSubmitting(true);
    try {
      await onSubmit(text, lat, lng, zoneId);
      setText('');
      onClose();
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[1000] flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-2xl relative">
        
        {/* Close button */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 transition"
        >
          <X className="w-4 h-4" />
        </button>

        {/* Title */}
        <div>
          <h2 className="text-base font-extrabold text-slate-100 flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-emerald-400"></span>
            Report Municipal Water Issue
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Citizen signals are parsed by the AI/NLP Layer and scored by the deterministic Incident Fusion Engine.
          </p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-bold text-slate-300">Describe the Water Problem</label>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={3}
              placeholder="e.g. Water hasn't come since morning near Dhaanish College..."
              className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-slate-100 focus:outline-none focus:border-cyan-400 placeholder:text-slate-600 resize-none"
              required
            ></textarea>
          </div>

          {/* Quick Preset Buttons */}
          <div className="space-y-1.5">
            <div className="text-[10px] uppercase font-bold text-slate-500 flex items-center gap-1">
              <Sparkles className="w-3 h-3 text-cyan-400" />
              Quick Sample Complaints (Chennai Grid):
            </div>
            <div className="flex flex-wrap gap-1.5">
              {sampleTexts.map((sample, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setText(sample)}
                  className="px-2.5 py-1 text-[11px] rounded-lg bg-slate-950 hover:bg-slate-800 border border-slate-800 text-slate-300 text-left transition"
                >
                  "{sample.substring(0, 38)}..."
                </button>
              ))}
            </div>
          </div>

          {/* Location & Zone */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="text-xs font-bold text-slate-300 flex items-center gap-1">
                <MapPin className="w-3 h-3 text-cyan-400" /> Target Zone
              </label>
              <select
                value={zoneId}
                onChange={(e) => {
                  setZoneId(e.target.value);
                  if (e.target.value === 'ZONE_A') { setLat(12.8794); setLng(80.0526); }
                  if (e.target.value === 'ZONE_B') { setLat(12.9229); setLng(80.1174); }
                  if (e.target.value === 'ZONE_C') { setLat(12.8342); setLng(79.9482); }
                }}
                className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-cyan-400"
              >
                <option value="ZONE_A">Padappai/Vanchuvancherry (Dhaanish Corridor)</option>
                <option value="ZONE_B">Tambaram West Sector (Zone B)</option>
                <option value="ZONE_C">Oragadam Industrial Belt (Zone C)</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-bold text-slate-300">Coordinates</label>
              <div className="text-xs font-mono bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-slate-400">
                {lat.toFixed(4)}, {lng.toFixed(4)}
              </div>
            </div>
          </div>

          {/* Submit */}
          <button
            type="submit"
            disabled={isSubmitting || !text.trim()}
            className="w-full py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-extrabold text-xs shadow-lg shadow-cyan-500/20 transition flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            {isSubmitting ? 'Processing NLP Extraction...' : 'Submit Citizen Complaint'}
          </button>
        </form>

      </div>
    </div>
  );
};
