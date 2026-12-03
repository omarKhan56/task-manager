import { getToken } from "./auth";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

// Thrown for any non-2xx response so callers can show res.message.
export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };

  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let res;
  try {
    res = await fetch(`${BASE_URL}${path}`, { ...options, headers });
  } catch (err) {
    // fetch only rejects when the server is unreachable
    throw new ApiError("Cannot reach the server. Is the Django API running?", 0);
  }

  if (res.status === 204) return null;

  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (!res.ok) {
    const message =
      (data && (data.detail || data.message)) ||
      (res.status === 429
        ? "Too many login attempts. Please wait a minute and try again."
        : "Something went wrong. Please try again.");
    throw new ApiError(message, res.status);
  }

  return data;
}

export const api = {
  login: (username, password) =>
    request("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),

  logout: () => request("/auth/logout/", { method: "POST", body: JSON.stringify({}) }),

  me: () => request("/auth/me/"),

  listTasks: (status) => request(`/tasks/?status=${status || "all"}`),

  createTask: (task) =>
    request("/tasks/", { method: "POST", body: JSON.stringify(task) }),

  updateTask: (id, changes) =>
    request(`/tasks/${id}/`, { method: "PATCH", body: JSON.stringify(changes) }),

  deleteTask: (id) => request(`/tasks/${id}/`, { method: "DELETE" }),
};
