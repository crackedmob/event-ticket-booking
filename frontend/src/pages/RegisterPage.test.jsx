import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "../auth/AuthContext.jsx";
import { USER, mockApi } from "../test/mockApi.js";
import RegisterPage from "./RegisterPage.jsx";

function renderRegister() {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={["/register"]}>
        <Routes>
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/login" element={<p>login page</p>} />
          <Route path="/" element={<p>home page</p>} />
        </Routes>
      </MemoryRouter>
    </AuthProvider>,
  );
}

async function fillAndSubmit({ name = "Asha", email = "asha@example.com", password = "password123" }) {
  await userEvent.type(screen.getByLabelText("Name"), name);
  await userEvent.type(screen.getByLabelText("Email"), email);
  await userEvent.type(screen.getByLabelText("Password"), password);
  await userEvent.click(screen.getByRole("button", { name: "Create account" }));
}

test("registering creates the account, logs in and opens the home page", async () => {
  const { calls } = mockApi({
    "POST /api/auth/register": { status: 201, body: USER },
    "POST /api/auth/login": { body: { access_token: "tok", token_type: "bearer" } },
    "GET /api/auth/me": { body: USER },
  });
  renderRegister();

  await fillAndSubmit({});

  expect(await screen.findByText("home page")).toBeInTheDocument();
  expect(calls[0].path).toBe("/api/auth/register");
  expect(calls[0].body).toEqual({
    name: "Asha",
    email: "asha@example.com",
    password: "password123",
  });
  expect(calls[1].path).toBe("/api/auth/login");
});

test("a short password is refused before anything is sent", async () => {
  const { calls } = mockApi({});
  renderRegister();

  await fillAndSubmit({ password: "short" });

  expect(await screen.findByRole("alert")).toHaveTextContent("at least 8 characters");
  expect(calls).toHaveLength(0);
});

test("an email that is already registered shows the server's message", async () => {
  mockApi({
    "POST /api/auth/register": { status: 409, body: { detail: "Email already registered" } },
  });
  renderRegister();

  await fillAndSubmit({});

  expect(await screen.findByRole("alert")).toHaveTextContent("Email already registered");
});

test("links to the login page", async () => {
  mockApi({});
  renderRegister();

  await userEvent.click(screen.getByRole("link", { name: /log in/i }));

  expect(screen.getByText("login page")).toBeInTheDocument();
});
