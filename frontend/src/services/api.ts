const API_BASE = "https://aqua-sentinel-backend.onrender.com/api/v1";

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

export const api = {
  getHealth: async () => {
    const res = await fetch(`${API_BASE}/health`);
    return res.json();
  },

  getComplaints: async (): Promise<Complaint[]> => {
    const res = await fetch(`${API_BASE}/complaints`);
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
    const res = await fetch(`${API_BASE}/incidents/active`);
    return res.json();
  },

  verifyIncident: async (incidentId: string, operatorName = "Chief Operator"): Promise<any> => {
    const res = await fetch(`${API_BASE}/incidents/${incidentId}/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ operator_name: operatorName }),
    });
    return res.json();
  },

  assignIncident: async (incidentId: string, teamName = "Rapid Response Alpha"): Promise<any> => {
    const res = await fetch(`${API_BASE}/incidents/${incidentId}/assign`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ team_name: teamName }),
    });
    return res.json();
  },

  getLiveSensors: async (): Promise<SensorData[]> => {
    const res = await fetch(`${API_BASE}/sensors/live`);
    return res.json();
  },

  triggerScenarioStep: async (step: number, zoneId = "ZONE_A"): Promise<any> => {
    const res = await fetch(`${API_BASE}/simulator/scenario/trigger`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ step, zone_id: zoneId }),
    });
    return res.json();
  },

  resetSimulator: async (): Promise<any> => {
    const res = await fetch(`${API_BASE}/simulator/reset`, { method: "POST" });
    return res.json();
  },

  getFieldAssignments: async (): Promise<FieldAssignment[]> => {
    const res = await fetch(`${API_BASE}/field/assignments`);
    return res.json();
  },

  submitFieldUpdate: async (assignmentId: number, statusChange: string, notes: string, actor = "Tech Dave"): Promise<any> => {
    const res = await fetch(`${API_BASE}/field/updates?assignment_id=${assignmentId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ actor, status_change: statusChange, notes }),
    });
    return res.json();
  }
};
