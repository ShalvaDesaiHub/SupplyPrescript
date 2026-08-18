const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }
  return response.json();
}

export const getShipments = () => request("/api/shipments");
export const analyzeShipment = (id) => request(`/api/analyze/${id}`, { method: "POST" });
export const executeDecision = (id, payload) =>
  request(`/api/decisions/${id}/execute`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
export const getDecisions = () => request("/api/decisions");
export const getROI = () => request("/api/roi");
export const evaluate = () => request("/api/evaluate");
export const retrain = () => request("/api/retrain");
export const getModelInfo = () => request("/api/model-info");
