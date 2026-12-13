import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { getToken, saveToken } from "../api/token.js";
import { ADMIN, USER, mockApi } from "../test/mockApi.js";
import { AuthProvider, useAuth } from "./AuthContext.jsx";
import { RequireAdmin, RequireAuth } from "./guards.jsx";

function Who() {
  const { user, loading, logout } = useAuth();
  if (loading) return <p>loading</p>;
  return (
    <div>
      <p>{user ? `signed in as ${user.name}` : "signed out"}</p>
      <button onClick={logout}>log out</button>
    </div>
  );
}

function renderWho() {
  return render(
    <AuthProvider>
      <Who />
    </AuthProvider>,
  );
}

describe("AuthProvider", () => {
  test("starts signed out when there is no saved token", async () => {
    const { calls } = mockApi({});

    renderWho();

    expect(await screen.findByText("signed out")).toBeInTheDocument();
    expect(calls).toHaveLength(0);
  });

  test("restores the session from a saved token", async () => {
    saveToken("good");
    mockApi({ "GET /api/auth/me": { body: USER } });

    renderWho();

    expect(await screen.findByText("signed in as Asha")).toBeInTheDocument();
  });

  test("drops a token the server no longer accepts", async () => {
    saveToken("expired");
    mockApi({ "GET /api/auth/me": { status: 401, body: { detail: "Not authenticated" } } });

    renderWho();

    expect(await screen.findByText("signed out")).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });

  test("logging out clears the token", async () => {
    saveToken("good");
    mockApi({ "GET /api/auth/me": { body: USER } });
    renderWho();
    await screen.findByText("signed in as Asha");

    await userEvent.click(screen.getByRole("button", { name: "log out" }));

    expect(screen.getByText("signed out")).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });
});

function renderGuarded(initialPath, routes) {
  mockApi(routes);
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[initialPath]}>
        <Routes>
          <Route path="/login" element={<p>login page</p>} />
          <Route element={<RequireAuth />}>
            <Route path="/events" element={<p>events page</p>} />
            <Route element={<RequireAdmin />}>
              <Route path="/admin" element={<p>admin page</p>} />
            </Route>
          </Route>
        </Routes>
      </MemoryRouter>
    </AuthProvider>,
  );
}

describe("route guards", () => {
  test("a visitor who is not logged in is sent to the login page", async () => {
    renderGuarded("/events", {});

    expect(await screen.findByText("login page")).toBeInTheDocument();
  });

  test("a logged-in user can open a protected page", async () => {
    saveToken("good");
    renderGuarded("/events", { "GET /api/auth/me": { body: USER } });

    expect(await screen.findByText("events page")).toBeInTheDocument();
  });

  test("a regular user cannot open an admin page", async () => {
    saveToken("good");
    renderGuarded("/admin", { "GET /api/auth/me": { body: USER } });

    expect(await screen.findByText(/administrators only/i)).toBeInTheDocument();
    expect(screen.queryByText("admin page")).not.toBeInTheDocument();
  });

  test("an admin can open an admin page", async () => {
    saveToken("good");
    renderGuarded("/admin", { "GET /api/auth/me": { body: ADMIN } });

    await waitFor(() => expect(screen.getByText("admin page")).toBeInTheDocument());
  });
});
