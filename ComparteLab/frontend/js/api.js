const isLocalStatic =
  window.location.protocol === "file:" ||
  ["5500", "5173", "3000"].includes(window.location.port);

export const API_BASE = isLocalStatic ? "http://127.0.0.1:8000" : "";

export function getToken() {
  return localStorage.getItem("compartelab_token");
}

export function setSession(token, usuario) {
  localStorage.setItem("compartelab_token", token);
  localStorage.setItem("compartelab_user", JSON.stringify(usuario));
}

export function clearSession() {
  localStorage.removeItem("compartelab_token");
  localStorage.removeItem("compartelab_user");
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem("compartelab_user");
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function apiRequest(path, options = {}) {
  const correlationId =
    typeof crypto !== "undefined" && crypto.randomUUID
      ? crypto.randomUUID()
      : `cl-${Date.now()}-${Math.random().toString(16).slice(2)}`;

  const headers = {
    "X-Correlation-ID": correlationId,
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(options.headers || {}),
  };

  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    const err = new Error("No se pudo conectar con el servidor de ComparteLab.");
    err.correlationId = correlationId;
    throw err;
  }

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401 && !path.includes("/auth/login")) {
      clearSession();
      window.dispatchEvent(new CustomEvent("compartelab:unauthorized"));
    }
    const errInfo = data?.error || {};
    const err = new Error(errInfo.mensaje || `Error HTTP ${response.status}`);
    err.status = response.status;
    err.codigo = errInfo.codigo || "ERROR_API";
    err.correlationId = errInfo.correlation_id || response.headers.get("X-Correlation-ID") || correlationId;
    throw err;
  }

  return data;
}
