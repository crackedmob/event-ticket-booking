import { describeError } from "../lib/format.js";
import { clearToken, getToken } from "./token.js";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

let onUnauthorized = null;

/** The app registers a function that logs the user out when the server says the session ended. */
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler;
}

/**
 * Call the API. `public: true` marks calls such as login where a 401 means "wrong
 * password", not "your session expired".
 */
export async function request(path, { method = "GET", body, public: isPublic = false } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Is the backend running?");
  }

  if (response.status === 204) return null;

  let data = null;
  try {
    data = await response.json();
  } catch {
    /* an empty or non-JSON body */
  }

  if (!response.ok) {
    if (response.status === 401 && !isPublic) {
      clearToken();
      if (onUnauthorized) onUnauthorized();
    }
    throw new ApiError(response.status, describeError(data?.detail));
  }
  return data;
}
