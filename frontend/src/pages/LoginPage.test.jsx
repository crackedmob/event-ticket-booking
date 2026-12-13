import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { getToken } from "../api/token.js";
import { AuthProvider } from "../auth/AuthContext.jsx";
import { USER, mockApi } from "../test/mockApi.js";
import LoginPage from "./LoginPage.jsx";

function renderLogin() {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={["/login"]}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<p>register page</p>} />
          <Route path="/" element={<p>home page</p>} />
        </Routes>
      </MemoryRouter>
    </AuthProvider>,
  );
}

async function fillAndSubmit(email, password) {
  await userEvent.type(screen.getByLabelText("Email"), email);
  await userEvent.type(screen.getByLabelText("Password"), password);
  await userEvent.click(screen.getByRole("button", { name: "Log in" }));
}

test("a successful login saves the token and opens the home page", async () => {
  const { calls } = mockApi({
    "POST /api/auth/login": { body: { access_token: "tok", token_type: "bearer" } },
    "GET /api/auth/me": { body: USER },
  });
  renderLogin();

  await fillAndSubmit("asha@example.com", "password123");

  expect(await screen.findByText("home page")).toBeInTheDocument();
  expect(calls[0].body).toEqual({ email: "asha@example.com", password: "password123" });
  expect(getToken()).toBe("tok");
});

test("a wrong password shows the server's message and stays on the page", async () => {
  mockApi({
    "POST /api/auth/login": { status: 401, body: { detail: "Invalid email or password" } },
  });
  renderLogin();

  await fillAndSubmit("asha@example.com", "wrong-password");

  expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password");
  expect(getToken()).toBeNull();
  expect(screen.queryByText("home page")).not.toBeInTheDocument();
});

test("links to the register page", async () => {
  mockApi({});
  renderLogin();

  await userEvent.click(screen.getByRole("link", { name: /create an account/i }));

  expect(screen.getByText("register page")).toBeInTheDocument();
});
