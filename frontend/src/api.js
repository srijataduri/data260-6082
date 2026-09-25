const API_BASE = "http://localhost:8682";

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });

  let data = null;

  if (response.status !== 204) {
    data = await response.json();
  }

  if (!response.ok) {
    const message =
      data?.detail ||
      "The server could not complete the request.";

    throw new Error(
      typeof message === "string"
        ? message
        : JSON.stringify(message),
    );
  }

  return data;
}

export function login(email, password) {
  return apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({
      email,
      password,
    }),
  });
}

export function logout() {
  return apiRequest("/api/auth/logout", {
    method: "POST",
  });
}

export function getAuthenticationStatus() {
  return apiRequest("/api/auth/me");
}

export function getIncidents(pageSize = 50) {
  return apiRequest(
    `/api/hw4/incidents?page=1&page_size=${pageSize}`,
  );
}

export function createIncident(incident) {
  return apiRequest("/api/hw4/incidents", {
    method: "POST",
    body: JSON.stringify(incident),
  });
}

export function updateIncident(
  incidentId,
  incident,
) {
  return apiRequest(
    `/api/hw4/incidents/${incidentId}`,
    {
      method: "PUT",
      body: JSON.stringify(incident),
    },
  );
}

export function deleteIncident(incidentId) {
  return apiRequest(
    `/api/hw4/incidents/${incidentId}`,
    {
      method: "DELETE",
    },
  );
}