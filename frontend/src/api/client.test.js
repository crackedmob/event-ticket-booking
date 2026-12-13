import { ApiError, request, setUnauthorizedHandler } from "./client.js";
import { clearToken, getToken, saveToken } from "./token.js";

function respond(status, body) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  });
}

describe("request", () => {
  test("sends JSON and returns the parsed response", async () => {
    const fetchMock = vi.fn(() => respond(200, { ok: true }));
    vi.stubGlobal("fetch", fetchMock);

    const result = await request("/api/events/1/book", { method: "POST", body: { tickets: 2 } });

    expect(result).toEqual({ ok: true });
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/events/1/book");
    expect(options.method).toBe("POST");
    expect(options.headers["Content-Type"]).toBe("application/json");
    expect(JSON.parse(options.body)).toEqual({ tickets: 2 });
  });

  test("adds the saved token as a bearer header", async () => {
    saveToken("abc123");
    const fetchMock = vi.fn(() => respond(200, []));
    vi.stubGlobal("fetch", fetchMock);

    await request("/api/events");

    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe("Bearer abc123");
  });

  test("sends no authorization header when logged out", async () => {
    const fetchMock = vi.fn(() => respond(200, []));
    vi.stubGlobal("fetch", fetchMock);

    await request("/api/events");

    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBeUndefined();
  });

  test("returns null for an empty 204 response", async () => {
    vi.stubGlobal("fetch", vi.fn(() => respond(204)));

    expect(await request("/api/events/1", { method: "DELETE" })).toBeNull();
  });

  test("throws an ApiError carrying the status and the server's message", async () => {
    vi.stubGlobal("fetch", vi.fn(() => respond(409, { detail: "Not enough seats available" })));

    const error = await request("/api/events/1/book", { method: "POST", body: { tickets: 9 } }).catch(
      (e) => e,
    );

    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(409);
    expect(error.message).toBe("Not enough seats available");
  });

  test("describes validation errors", async () => {
    const detail = [{ loc: ["body", "tickets"], msg: "Input should be at least 1" }];
    vi.stubGlobal("fetch", vi.fn(() => respond(422, { detail })));

    await expect(request("/api/events/1/book", { method: "POST", body: {} })).rejects.toThrow(
      "tickets: Input should be at least 1",
    );
  });

  test("a 401 clears the token and tells the app", async () => {
    saveToken("expired");
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    vi.stubGlobal("fetch", vi.fn(() => respond(401, { detail: "Not authenticated" })));

    await expect(request("/api/events")).rejects.toThrow("Not authenticated");

    expect(getToken()).toBeNull();
    expect(handler).toHaveBeenCalledOnce();
    setUnauthorizedHandler(null);
  });

  test("a failed login does not count as an expired session", async () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    vi.stubGlobal("fetch", vi.fn(() => respond(401, { detail: "Invalid email or password" })));

    await expect(
      request("/api/auth/login", { method: "POST", body: {}, public: true }),
    ).rejects.toThrow("Invalid email or password");

    expect(handler).not.toHaveBeenCalled();
    setUnauthorizedHandler(null);
  });

  test("explains a network failure", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))));

    await expect(request("/api/events")).rejects.toThrow("Cannot reach the server");
  });
});

describe("token storage", () => {
  test("saves, reads and clears the token", () => {
    expect(getToken()).toBeNull();
    saveToken("t");
    expect(getToken()).toBe("t");
    clearToken();
    expect(getToken()).toBeNull();
  });
});
