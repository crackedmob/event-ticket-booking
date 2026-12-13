import { vi } from "vitest";

/**
 * Replaces fetch with a fake server. `routes` maps "METHOD /path" to either a
 * response ({ status?, body? }) or a function that receives the request and returns one.
 * Every request is recorded in `calls`; a request with no route fails the test loudly.
 */
export function mockApi(routes) {
  const calls = [];
  const fetchMock = vi.fn((url, options = {}) => {
    const method = options.method ?? "GET";
    const parsed = new URL(url, "http://localhost");
    const call = {
      method,
      path: parsed.pathname,
      query: parsed.searchParams,
      body: options.body ? JSON.parse(options.body) : undefined,
      headers: options.headers ?? {},
    };
    calls.push(call);
    const route = routes[`${method} ${parsed.pathname}`];
    if (!route) return Promise.reject(new Error(`Unexpected request: ${method} ${parsed.pathname}`));
    const { status = 200, body = null } = typeof route === "function" ? route(call) : route;
    return Promise.resolve({
      ok: status >= 200 && status < 300,
      status,
      json: () => Promise.resolve(body),
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls, fetchMock };
}

export const USER = { id: 1, name: "Asha", email: "asha@example.com", role: "user" };
export const ADMIN = { id: 2, name: "Admin", email: "admin@example.com", role: "admin" };

let nextEventId = 1;

/** Builds an event the way the API returns it; override any field. */
export function makeEvent(overrides = {}) {
  const id = nextEventId++;
  return {
    id,
    event_code: `EVT-${id}`,
    name: `Event ${id}`,
    venue: "Main Hall",
    category: "concert",
    starts_at: "2031-06-01T19:00:00Z",
    ticket_price: 100,
    seats_available: 50,
    ...overrides,
  };
}
