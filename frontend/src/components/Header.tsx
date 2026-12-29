import React, { useState } from 'react';
import { Droplet, ShieldCheck, RefreshCw, Play, ShieldAlert, Radio, LogIn, LogOut } from 'lucide-react';
import type { AuthUser } from './LoginModal';

interface HeaderProps {
  activeRole: 'AUTHORITY' | 'FIELD' | 'CITIZEN';
  setActiveRole: (role: 'AUTHORITY' | 'FIELD' | 'CITIZEN') => void;
  avgDataTrust: number;
  activeIncidentCount: number;
  onTriggerScenario: (step: number) => void;
  onLaunchDemo: () => void;
  onResetDemo: () => void;
  isSimulating: boolean;
  onOpenCitizenModal: () => void;
  authUser: AuthUser | null;
  onOpenLoginModal: () => void;
  onLogout: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  activeRole,
  setActiveRole,
  avgDataTrust,
  activeIncidentCount,
  onTriggerScenario,
  onLaunchDemo,
  onResetDemo,
  isSimulating,
  onOpenCitizenModal,
  authUser,
  onOpenLoginModal,
  onLogout
}) => {
  const [showDemoControls, setShowDemoControls] = useState(false);

  return (
    <header className="bg-gradient-to-r from-slate-900/95 via-slate-900/90 to-slate-950/95 border-b border-cyan-500/20 backdrop-blur-md sticky top-0 z-50 px-4 py-1.5 shadow-lg shadow-slate-950/50">
      <div className="max-w-[1920px] mx-auto flex flex-col xl:flex-row xl:items-center justify-between gap-2">
        
        {/* Left Branding */}
        <div className="flex items-center gap-3">
          <div className="relative flex items-center justify-center w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 shadow-[0_0_15px_rgba(6,182,212,0.3)]">
            <Droplet className="w-6 h-6 animate-pulse" />
            <span className="absolute -top-1 -right-1 flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-cyan-500"></span>
            </span>
          </div>

          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-extrabold tracking-tight text-slate-100 flex items-center gap-1.5">
                AQUA-SENTINEL
                <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 tracking-widest uppercase">
                  PROTOTYPE v1.0
                </span>
              </h1>
            </div>
            <p className="text-xs text-slate-400 font-medium hidden sm:block">
              AI-powered urban water crisis detection, evidence analysis, and field response platform.
            </p>
          </div>
        </div>

        {/* System Health Indicators */}
        <div className="flex flex-wrap items-center gap-3 text-xs">
          
          {/* Data Trust Gauge */}
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-800/80 border border-slate-700/60" title="The Data Trust Layer reduces the risk of unreliable sensor data contributing to false alerts.">
            <ShieldCheck className={`w-4 h-4 ${avgDataTrust >= 80 ? 'text-emerald-400' : 'text-amber-400'}`} />
            <div>
              <div className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">Data Trust</div>
              <div className={`font-mono font-bold ${avgDataTrust >= 80 ? 'text-emerald-400' : 'text-amber-400'}`}>
                {avgDataTrust.toFixed(1)}% ({avgDataTrust >= 80 ? 'HIGH' : 'LIMITED'})
              </div>
            </div>
          </div>

          {/* Active Incidents Badge */}
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-800/80 border border-slate-700/60">
            <ShieldAlert className={`w-4 h-4 ${activeIncidentCount > 0 ? 'text-rose-400 animate-pulse' : 'text-slate-400'}`} />
            <div>
              <div className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">Fused Incidents</div>
              <div className="font-mono font-bold text-slate-100">
                {activeIncidentCount} ACTIVE
              </div>
            </div>
          </div>

          {/* Role Switcher */}
          <div className="flex items-center p-1 rounded-xl bg-slate-950 border border-slate-800">
            <button
              onClick={() => setActiveRole('AUTHORITY')}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                activeRole === 'AUTHORITY'
                  ? 'bg-cyan-500 text-slate-950 shadow-[0_0_12px_rgba(6,182,212,0.4)] font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Authority Command
            </button>
            <button
              onClick={() => (authUser ? setActiveRole('FIELD') : onOpenLoginModal())}
              title={authUser ? 'Switch to Field App' : 'Sign in required to access Field App'}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                activeRole === 'FIELD'
                  ? 'bg-cyan-500 text-slate-950 shadow-[0_0_12px_rgba(6,182,212,0.4)] font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Field App
            </button>
            <button
              onClick={onOpenCitizenModal}
              className="px-3 py-1 rounded-lg text-xs font-semibold bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30 border border-emerald-500/40 transition-all flex items-center gap-1 ml-1"
            >
              + Report Water Issue
            </button>
          </div>
        </div>

        {/* DEMO MODE TOGGLE & SCENARIO SIMULATOR */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={isSimulating}
            onClick={() => {
              if (!authUser) {
                onOpenLoginModal();
                return;
              }
              setShowDemoControls(true);
              onLaunchDemo();
            }}
            className="px-3 py-1.5 rounded-lg text-xs font-bold bg-cyan-500 hover:bg-cyan-400 text-slate-950 shadow-[0_0_12px_rgba(6,182,212,0.35)] transition flex items-center gap-1.5 disabled:opacity-50"
            title={authUser ? 'Run full simulated pipe burst demo (Steps 1–3)' : 'Sign in to launch simulated demo'}
          >
            <Play className="w-3.5 h-3.5 fill-slate-950" />
            <span>Launch Demo</span>
          </button>

          <button
            type="button"
            onClick={() => setShowDemoControls((prev) => !prev)}
            className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold border transition flex items-center gap-1.5 ${
              showDemoControls
                ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'
                : 'bg-slate-900 text-slate-400 hover:text-slate-200 border-slate-800'
            }`}
            title="Toggle Demo Scenario Controls"
          >
            <Radio className="w-3.5 h-3.5" />
            <span>Demo Mode</span>
          </button>

          {showDemoControls && (
            <div className="flex items-center gap-1.5 bg-slate-950/80 p-1 rounded-xl border border-cyan-500/30">
              <button
                disabled={!authUser || isSimulating}
                onClick={() => onTriggerScenario(1)}
                className="px-2.5 py-1 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition flex items-center gap-1 disabled:opacity-50"
                title={authUser ? 'Trigger low pressure complaint near Dhaanish College' : 'Sign in required'}
              >
                <Play className="w-3 h-3 text-cyan-400" />
                Step 1
              </button>

              <button
                disabled={!authUser || isSimulating}
                onClick={() => onTriggerScenario(2)}
                className="px-2.5 py-1 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition flex items-center gap-1 disabled:opacity-50"
                title={authUser ? 'Trigger slow flow complaint near Vanchuvancherry' : 'Sign in required'}
              >
                <Play className="w-3 h-3 text-amber-400" />
                Step 2
              </button>

              <button
                disabled={!authUser || isSimulating}
                onClick={() => onTriggerScenario(3)}
                className="px-2.5 py-1 text-xs font-medium rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/40 font-semibold transition flex items-center gap-1 disabled:opacity-50"
                title={authUser ? 'Trigger outage complaint + sensor anomaly + FUSION ALERT' : 'Sign in required'}
              >
                <Play className="w-3 h-3 text-rose-400 fill-rose-400" />
                Step 3
              </button>

              <button
                disabled={!authUser || isSimulating}
                onClick={onResetDemo}
                className="px-2.5 py-1 text-xs font-medium rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-slate-200 border border-slate-800 transition flex items-center gap-1 disabled:opacity-50"
                title={authUser ? 'Reset Demo State to T=0 Baseline' : 'Sign in required'}
              >
                <RefreshCw className="w-3 h-3" />
                Reset
              </button>
            </div>
          )}
        </div>

        {/* Right Controls */}
        <div className="flex flex-wrap items-center gap-2">
          {authUser ? (
            <div className="flex items-center gap-2 px-2.5 py-1 rounded-lg bg-slate-800 border border-slate-700 text-xs">
              <span className="text-cyan-400 font-bold">{authUser.username}</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-700 text-slate-300 font-semibold">
                {authUser.role}
              </span>
              <button
                type="button"
                onClick={onLogout}
                className="text-slate-400 hover:text-rose-400 flex items-center gap-1 ml-1"
                title="Logout"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Logout</span>
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenLoginModal}
              className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold flex items-center gap-1.5 transition"
            >
              <LogIn className="w-3.5 h-3.5" />
              <span>Sign In</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
};
