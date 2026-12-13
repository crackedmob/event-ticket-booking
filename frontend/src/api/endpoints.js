import { request } from "./client.js";

export const login = (email, password) =>
  request("/api/auth/login", { method: "POST", body: { email, password }, public: true });

export const register = (name, email, password) =>
  request("/api/auth/register", { method: "POST", body: { name, email, password }, public: true });

export const getMe = () => request("/api/auth/me");

/** Upcoming events; `filters` holds only the fields that were filled in. */
export function searchEvents(filters = {}) {
  const query = new URLSearchParams(filters).toString();
  return request(`/api/events/search${query ? `?${query}` : ""}`);
}

export const bookEvent = (eventId, tickets) =>
  request(`/api/events/${eventId}/book`, { method: "POST", body: { tickets } });

export const getMyBookings = () => request("/api/bookings/me");

export const cancelBooking = (bookingId) =>
  request(`/api/bookings/${bookingId}/cancel`, { method: "POST" });

export const createEvent = (details) => request("/api/events", { method: "POST", body: details });

export const updateEvent = (eventId, details) =>
  request(`/api/events/${eventId}`, { method: "PUT", body: details });

export const deleteEvent = (eventId) => request(`/api/events/${eventId}`, { method: "DELETE" });

export const addSeats = (eventId, seats) =>
  request(`/api/events/${eventId}/add-seats`, { method: "POST", body: { seats } });
