import axios from "axios";

export const apiClient = axios.create({
  baseURL: "http://localhost:8682",
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});


function extractError(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (detail) {
    return JSON.stringify(detail);
  }

  return error.message || "The server could not complete the request.";
}


async function apiRequest(config) {
  try {
    const response = await apiClient.request(config);
    return response.data;
  } catch (error) {
    throw new Error(extractError(error));
  }
}


export function login(email, password) {
  return apiRequest({
    url: "/api/auth/login",
    method: "POST",
    data: {
      email,
      password,
    },
  });
}


export function logout() {
  return apiRequest({
    url: "/api/auth/logout",
    method: "POST",
  });
}


export function getAuthenticationStatus() {
  return apiRequest({
    url: "/api/auth/me",
    method: "GET",
  });
}


export function getIncidents(pageSize = 50) {
  return apiRequest({
    url: "/api/hw5/incidents",
    method: "GET",
    params: {
      page: 1,
      page_size: pageSize,
    },
  });
}


export function createIncident(incident) {
  return apiRequest({
    url: "/api/hw5/incidents",
    method: "POST",
    data: incident,
  });
}


export function updateIncident(incidentId, incident) {
  return apiRequest({
    url: `/api/hw5/incidents/${incidentId}`,
    method: "PUT",
    data: incident,
  });
}


export function deleteIncident(incidentId) {
  return apiRequest({
    url: `/api/hw5/incidents/${incidentId}`,
    method: "DELETE",
  });
}


export function getAgencies(pageSize = 100) {
  return apiRequest({
    url: "/api/hw5/agencies",
    method: "GET",
    params: {
      page: 1,
      page_size: pageSize,
    },
  });
}


export function createAgency(agency) {
  return apiRequest({
    url: "/api/hw5/agencies",
    method: "POST",
    data: agency,
  });
}


export function updateAgency(agencyId, agency) {
  return apiRequest({
    url: `/api/hw5/agencies/${agencyId}`,
    method: "PUT",
    data: agency,
  });
}


export function deleteAgency(agencyId) {
  return apiRequest({
    url: `/api/hw5/agencies/${agencyId}`,
    method: "DELETE",
  });
}

export function runBikeCostAgent(
  csvFile,
  pricingUrl,
) {
  const formData = new FormData();

  formData.append("csv_file", csvFile);
  formData.append("pricing_url", pricingUrl);

  return apiRequest({
    url: "/api/hw7/bike-cost/run",
    method: "POST",
    data: formData,
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
}
