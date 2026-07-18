import axios from "axios";

const api = axios.create({
  baseURL:
    typeof window === "undefined"
      ? process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
      : "",
  timeout: 30000,
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("agri_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 — redirect to login
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("agri_token");
      window.location.href = "/auth/login";
    }
    return Promise.reject(err);
  }
);

// ── Auth ──────────────────────────────────────────────────────────────────────
export const authApi = {
  register: (data: { email: string; full_name: string; password: string }) =>
    api.post("/api/v1/auth/register", data),
  login: (email: string, password: string) => {
    const form = new FormData();
    form.append("username", email);
    form.append("password", password);
    return api.post("/api/v1/auth/login", form);
  },
  me: () => api.get("/api/v1/auth/me"),
};

// ── Fertilizer ────────────────────────────────────────────────────────────────
export const fertilizerApi = {
  recommend: (soil: SoilInput) => api.post("/api/v1/fertilizer/recommend", soil),
  history:   (limit = 10) => api.get(`/api/v1/fertilizer/history?limit=${limit}`),
};

// ── Pesticide ─────────────────────────────────────────────────────────────────
export const pesticideApi = {
  detect:  (file: File) => {
    const form = new FormData();
    form.append("image", file);
    return api.post("/api/v1/pesticide/detect", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  history: (limit = 10) => api.get(`/api/v1/pesticide/history?limit=${limit}`),
};

// ── Compliance ────────────────────────────────────────────────────────────────
export const complianceApi = {
  check: (substance: string, substance_type = "pesticide") =>
    api.post("/api/v1/compliance/check", { substance, substance_type }),
};

// ── Dashboard ─────────────────────────────────────────────────────────────────
export const dashboardApi = {
  stats:   () => api.get("/api/v1/dashboard/stats"),
  history: (limit = 20, skip = 0) =>
    api.get(`/api/v1/dashboard/history?limit=${limit}&skip=${skip}`),
};

// ── Types ─────────────────────────────────────────────────────────────────────
export interface SoilInput {
  ph: number;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  moisture: number;
  temperature: number;
  crop_type: string;
  location_lat?: number;
  location_lng?: number;
}

export interface FertilizerResult {
  fertilizer_type: string;
  dosage_kg_per_ha: number;
  application_method: string;
  schedule: string[];
  confidence_score: number;
  explanation: string;
  xai_features: { feature: string; importance: number }[];
  compliance_status: string;
  regulatory_ref: string | null;
  regulatory_body: string | null;
  notes: string | null;
}

export interface PesticideResult {
  pest_detected: string;
  severity: string;
  confidence: number;
  top_predictions: { pest: string; probability: number }[];
  pesticide: string;
  dosage_note: string;
  application_tip: string;
  compliance_status: string;
  regulatory_ref: string | null;
  regulatory_body: string | null;
  substituted: boolean;
  original_recommendation: string | null;
}

export interface DashboardStats {
  total_recommendations: number;
  avg_confidence: number;
  compliance_rate: number;
  hectares_covered: number;
}

export default api;
