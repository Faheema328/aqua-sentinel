import { useState, useEffect, useCallback, useRef } from 'react';
import { Header } from './components/Header';
import { MapContainer } from './components/MapContainer';
import { SignalFeed } from './components/SignalFeed';
import { EvidenceInspector } from './components/EvidenceInspector';
import { CitizenModal } from './components/CitizenModal';
import { FieldApp } from './components/FieldApp';
import { LoginModal } from './components/LoginModal';
import type { AuthUser } from './components/LoginModal';
import { api, getAuthToken } from './services/api';
import type { SensorData, Incident, Complaint } from './services/api';

export function App() {
  const [activeRole, setActiveRole] = useState<'AUTHORITY' | 'FIELD' | 'CITIZEN'>('AUTHORITY');
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [sensors, setSensors] = useState<SensorData[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);
  const [isCitizenModalOpen, setIsCitizenModalOpen] = useState(false);
  const [isSimulating, setIsSimulating] = useState(false);
  const isFetchingRef = useRef(false);
  const queuedFetchRef = useRef(false);

  // Restore authenticated session on startup if a bearer token exists
  useEffect(() => {
    const token = getAuthToken();
    if (!token) return;
    let cancelled = false;
    api.getMe()
      .then((user) => {
        if (cancelled) return;
        setAuthUser({
          username: user.username,
          role: user.role,
          team_name: user.team_name,
        });
        if (user.role === 'FIELD_TEAM') setActiveRole('FIELD');
      })
      .catch(() => {
        if (!cancelled) {
          api.logout();
          setAuthUser(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Poll backend data every 15 seconds only when authenticated, respecting role permissions
  const fetchData = useCallback(async (force = false) => {
    if (!authUser) return;
    if (isFetchingRef.current) {
      if (force) queuedFetchRef.current = true;
      return;
    }
    isFetchingRef.current = true;
    try {
      const [sensorRes, incidentRes, complaintRes] = await Promise.all([
        api.getLiveSensors(),
        api.getActiveIncidents(),
        authUser.role === 'AUTHORITY' ? api.getComplaints() : Promise.resolve([])
      ]);

      setSensors(sensorRes);
      setIncidents(incidentRes);
      setComplaints(complaintRes);

      // Auto-select first incident if none selected or previous disappeared
      if (incidentRes.length > 0) {
        if (!selectedIncidentId || !incidentRes.some(i => i.id === selectedIncidentId)) {
          setSelectedIncidentId(incidentRes[0].id);
        }
      } else {
        setSelectedIncidentId(null);
      }
    } catch (err) {
      console.error("Polling error:", err);
    } finally {
      isFetchingRef.current = false;
      if (queuedFetchRef.current) {
        queuedFetchRef.current = false;
        void fetchData(false);
      }
    }
  }, [authUser, selectedIncidentId]);

  useEffect(() => {
    if (!authUser) return;
    const initialTimer = setTimeout(() => {
      void fetchData();
    }, 0);
    const interval = setInterval(() => {
      if (!document.hidden) {
        void fetchData();
      }
    }, 15000);
    return () => {
      clearTimeout(initialTimer);
      clearInterval(interval);
    };
  }, [authUser, fetchData]);

  // Scenario Simulator Trigger Handler
  const handleTriggerScenario = async (step: number) => {
    setIsSimulating(true);
    try {
      await api.triggerScenarioStep(step, "ZONE_A");
      await fetchData();
    } catch (err) {
      console.error("Scenario error:", err);
    } finally {
      setIsSimulating(false);
    }
  };

  // Full Demo Launch Handler (runs Steps 1 -> 2 -> 3 sequentially with a single refresh)
  const handleLaunchDemo = async () => {
    setIsSimulating(true);
    try {
      await api.triggerScenarioStep(1, "ZONE_A");
      await api.triggerScenarioStep(2, "ZONE_A");
      await api.triggerScenarioStep(3, "ZONE_A");
      await fetchData();
    } catch (err) {
      console.error("Launch demo error:", err);
    } finally {
      setIsSimulating(false);
    }
  };

  // Reset Demo State Handler
  const handleResetDemo = async () => {
    setIsSimulating(true);
    try {
      await api.resetSimulator();
      setSelectedIncidentId(null);
      await fetchData();
    } catch (err) {
      console.error("Reset error:", err);
    } finally {
      setIsSimulating(false);
    }
  };

  // Human Verification Handler
  const handleVerifyIncident = async (id: string) => {
    try {
      await api.verifyIncident(id);
      setIncidents((prev) =>
        prev.map((inc) => (inc.id === id ? { ...inc, status: 'VERIFIED' } : inc))
      );
      void fetchData(true);
    } catch (err) {
      console.error("Verify error:", err);
    }
  };

  // Field Assignment Handler
  const handleAssignIncident = async (id: string, teamName: string) => {
    try {
      await api.assignIncident(id, teamName);
      setIncidents((prev) =>
        prev.map((inc) => (inc.id === id ? { ...inc, status: 'ASSIGNED' } : inc))
      );
      void fetchData(true);
    } catch (err) {
      console.error("Assign error:", err);
    }
  };

  // Citizen Complaint Submission Handler
  const handleSubmitComplaint = async (text: string, lat: number, lng: number, zoneId: string) => {
    try {
      await api.submitComplaint({ text, lat, lng, zone_id: zoneId });
      await fetchData();
    } catch (err) {
      console.error("Submit complaint error:", err);
    }
  };

  // Calculate Average Data Trust Score
  const avgDataTrust = sensors.length > 0
    ? sensors.reduce((acc, s) => acc + (s.data_trust?.score_pct || 0), 0) / sensors.length
    : 98.0;

  const selectedIncident = incidents.find(i => i.id === selectedIncidentId) || null;

  return (
    <div className="h-screen w-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden font-sans">
      
      {/* Top Header */}
      <Header
        activeRole={activeRole}
        setActiveRole={setActiveRole}
        avgDataTrust={avgDataTrust}
        activeIncidentCount={incidents.length}
        onTriggerScenario={handleTriggerScenario}
        onLaunchDemo={handleLaunchDemo}
        onResetDemo={handleResetDemo}
        isSimulating={isSimulating}
        onOpenCitizenModal={() => setIsCitizenModalOpen(true)}
        authUser={authUser}
        onOpenLoginModal={() => setIsLoginModalOpen(true)}
        onLogout={() => {
          api.logout();
          setAuthUser(null);
          setSensors([]);
          setIncidents([]);
          setComplaints([]);
          setSelectedIncidentId(null);
          setActiveRole('AUTHORITY');
        }}
      />

      {isLoginModalOpen && (
        <LoginModal
          onClose={() => setIsLoginModalOpen(false)}
          onSuccess={(user) => {
            setAuthUser(user);
            if (user.role === 'FIELD_TEAM') setActiveRole('FIELD');
            else setActiveRole('AUTHORITY');
            fetchData();
          }}
        />
      )}

      {/* Main View Area */}
      {activeRole === 'FIELD' ? (
        <main className="flex-1 overflow-y-auto bg-slate-950">
          <FieldApp authUser={authUser} onBackToAuthority={() => setActiveRole('AUTHORITY')} />
        </main>
      ) : (
        <main className="flex-1 p-3 gap-3 grid grid-cols-1 lg:grid-cols-12 overflow-hidden bg-slate-950">
          
          {/* Left Column (3 cols): Live Signal Feed & Fused Alerts */}
          <div className="lg:col-span-3 h-full overflow-hidden">
            <SignalFeed
              incidents={incidents}
              complaints={complaints}
              selectedIncidentId={selectedIncidentId}
              onSelectIncident={(id) => setSelectedIncidentId(id)}
              onOpenCitizenModal={() => setIsCitizenModalOpen(true)}
            />
          </div>

          {/* Center Column (5 cols): Interactive Leaflet Intelligence Map */}
          <div className="lg:col-span-5 h-full overflow-hidden">
            <MapContainer
              sensors={sensors}
              incidents={incidents}
              complaints={complaints}
              selectedIncidentId={selectedIncidentId}
              onSelectIncident={(id) => setSelectedIncidentId(id)}
            />
          </div>

          {/* Right Column (4 cols): Explainable Evidence Inspector */}
          <div className="lg:col-span-4 h-full overflow-hidden">
            <EvidenceInspector
              incident={selectedIncident}
              onVerify={handleVerifyIncident}
              onAssign={handleAssignIncident}
            />
          </div>

        </main>
      )}

      {/* Citizen Complaint Modal */}
      <CitizenModal
        isOpen={isCitizenModalOpen}
        onClose={() => setIsCitizenModalOpen(false)}
        onSubmit={handleSubmitComplaint}
      />

    </div>
  );
}

export default App;
