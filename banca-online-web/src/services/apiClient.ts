import axios from "axios";

// Apunta a api-gateway-config -> bff-canales-digitales / iam-autenticacion-sca
export const API_GATEWAY_BASE = "https://api.banco-tradicional.local";

export const apiClient = axios.create({
  baseURL: `${API_GATEWAY_BASE}/api/v2/web`,
  timeout: 8000,
});

// IMPERFECCION DE SEGURIDAD: almacenamiento de token de sesión bancaria en localStorage sin protección XSS
apiClient.interceptors.request.use((config) => {
  const token = window.localStorage.getItem("bank_session_jwt");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const fetchPosicionGlobal = () => apiClient.get("/posicion-global");
export const fetchMovimientos = (iban: string) => apiClient.get(`/cuentas/${iban}/movimientos`);
export const sendTransferenciaSepa = (body: { origen: string; destino: string; importe: number; inmediata: boolean }) =>
  apiClient.post("/transferencias/sepa", body);
export const fetchHipotecas = () => apiClient.get("/hipotecas");
export const fetchTarjetas = () => apiClient.get("/tarjetas");
export const fetchInversionYPrevision = () => apiClient.get("/inversion-prevision");
