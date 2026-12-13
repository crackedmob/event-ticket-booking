import { request } from "./client.js";

export const login = (email, password) =>
  request("/api/auth/login", { method: "POST", body: { email, password }, public: true });

export const register = (name, email, password) =>
  request("/api/auth/register", { method: "POST", body: { name, email, password }, public: true });

export const getMe = () => request("/api/auth/me");
