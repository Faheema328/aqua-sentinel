const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api/v1";

export interface Complaint {
  id: number;
  original_text: string;
  symptom: string;
  scope: string;
  time_clue: string;
  lat: number;
  lng: number;
  zone_id: string;
  is_simulated: boolean;
  created_at: string;
}

export interface Evidence {
  signal_type: string;
  contribution_points: number;
  description: string;
}

export interface Assignment {
  id: number;
  team_name: string;
  status: string;
  assigned_at: string;
}

export interface Incident {
  id: string;
  title: string;
  zone_id: string;
  status: string;
  evidence_score: number;
  data_trust_score: number;
  lat: number;
  lng: number;
  created_at: string;
  updated_at: string;
  evidences: Evidence[];
  assignments: Assignment[];
}

export interface SensorData {
  id: string;
  name: string;
  zone_id: string;
  lat: number;
  lng: number;
  baseline_pressure: number;
  current_pressure: number;
  current_flow: number;
  is_anomaly: boolean;
  recorded_at: string;
  data_trust: {
    score_pct: number;
    trust_factor: number;
    status: string;
    metrics?: {
      freshness: number;
      availability: number;
      validity: number;
      consistency: number;
    };
  };
}

export interface FieldAssignment {
  assignment_id: number;
  incident_id: string;
  team_name: string;
  status: string;
  incident_title: string;
  lat: number;
  lng: number;
  evidence_score: number;
  data_trust_score: number;
  assigned_at: string;
  updates: {
    actor: string;
    status_change: string;
    notes: string;
    created_at: string;
  }[];
}

const TOKEN_STORAGE_KEY = "aqua_sentinel_token";
let authToken: string | null = typeof window !== "undefined" ? window.localStorage.getItem(TOKEN_STORAGE_KEY) : null;

export const setAuthToken = (token: string | null) => {
  authToken = token;
  if (typeof window !== "undefined") {
    if (token) {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  }
};

export const getAuthToken = () => {
  if (!authToken && typeof window !== "undefined") {
    authToken = window.localStorage.getItem(TOKEN_STORAGE_KEY);
  }
  return authToken;
};

const authHeaders = (extra: Record<string, string> = {}): Record<string, string> => {
  const headers: Record<string, string> = { ...extra };
  if (authToken) {
    headers["Authorization"] = `Bearer ${authToken}`;
  }
  return headers;
};

export const api = {
  login: async (username: string, password: string) => {
    const attemptLogin = async () => {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 20000);
      try {
        const res = await fetch(`${API_BASE}/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
          signal: controller.signal,
        });
        if (res.status >= 502 && res.status <= 504) {
          throw new Error(`TRANSIENT_${res.status}`);
        }
        if (!res.ok) {
          const err = await res.json().catch(() => ({ detail: "Invalid credentials" }));
          throw new Error(err.detail || "Invalid credentials");
        }
        const data = await res.json();
        setAuthToken(data.access_token);
        return data;
      } finally {
        clearTimeout(timeoutId);
      }
    };

    try {
      return await attemptLogin();
    } catch (err: any) {
      const isTransient =
        err?.name === "AbortError" ||
        err?.name === "TypeError" ||
        (typeof err?.message === "string" && err.message.startsWith("TRANSIENT_"));
      if (!isTransient) {
        throw err;
      }
      await new Promise((r) => setTimeout(r, 1500));
      try {
        return await attemptLogin();
      } catch (retryErr: any) {
        if (retryErr?.name === "AbortError") {
          throw new Error("Request timed out. The server may be waking up—please try again.");
        }
        if (typeof retryErr?.message === "string" && retryErr.message.startsWith("TRANSIENT_")) {
          throw new Error("Server is waking up. Please try again in a few seconds.");
        }
        throw retryErr;
      }
    }
  },

  logout: () => {
    setAuthToken(null);
  },

  getMe: async () => {
    const res = await fetch(`${API_BASE}/auth/me`, {
      headers: authHeaders(),
    });
    if (!res.ok) {
      throw new Error("Session expired or invalid");
    }
    return res.json();
  },

  getHealth: async () => {
    const res = await fetch(`${API_BASE}/health`);
    return res.json();
  },

  getComplaints: async (): Promise<Complaint[]> => {
    const res = await fetch(`${API_BASE}/complaints`, { headers: authHeaders() });
    if (!res.ok) return [];
    return res.json();
  },

  submitComplaint: async (data: { text: string; lat: number; lng: number; zone_id?: string }): Promise<Complaint> => {
    const res = await fetch(`${API_BASE}/complaints`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    return res.json();
  },

  getActiveIncidents: async (): Promise<Incident[]> => {
    const res = await fetch(`${API_BASE}/incidents/active`, { headers: authHeaders() });
    if (!res.ok) return [];
    return res.json();
  },

  verifyIncident: async (incidentId: string, operatorName = "Chief Operator"): Promise<any> => {
    const res = await fetch(`${API_BASE}/incidents/${incidentId}/verify`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ operator_name: operatorName }),
    });
    return res.json();
  },

  assignIncident: async (incidentId: string, teamName = "Rapid Response Alpha"): Promise<any> => {
    const res = await fetch(`${API_BASE}/incidents/${incidentId}/assign`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ team_name: teamName }),
    });
    return res.json();
  },

  getLiveSensors: async (): Promise<SensorData[]> => {
    const res = await fetch(`${API_BASE}/sensors/live`, { headers: authHeaders() });
    if (!res.ok) return [];
    return res.json();
  },

  triggerScenarioStep: async (step: number, zoneId = "ZONE_A"): Promise<any> => {
    const res = await fetch(`${API_BASE}/simulator/scenario/trigger`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ step, zone_id: zoneId }),
    });
    return res.json();
  },

  resetSimulator: async (): Promise<any> => {
    const res = await fetch(`${API_BASE}/simulator/reset`, {
      method: "POST",
      headers: authHeaders(),
    });
    return res.json();
  },

  getFieldAssignments: async (): Promise<FieldAssignment[]> => {
    const res = await fetch(`${API_BASE}/field/assignments`, { headers: authHeaders() });
    if (!res.ok) return [];
    return res.json();
  },

  submitFieldUpdate: async (assignmentId: number, statusChange: string, notes: string, actor = "Tech Dave"): Promise<any> => {
    const res = await fetch(`${API_BASE}/field/updates?assignment_id=${assignmentId}`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ actor, status_change: statusChange, notes }),
    });
    return res.json();
  }
};
