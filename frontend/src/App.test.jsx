import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import App from "./App.jsx";
import { saveToken } from "./api/token.js";
import { ADMIN, USER, mockApi } from "./test/mockApi.js";

function renderApp(path, { me } = {}) {
  if (me) saveToken("token");
  mockApi({
    "GET /api/auth/me": me ? { body: me } : { status: 401, body: { detail: "Not authenticated" } },
    "GET /api/events/search": { body: [] },
    "GET /api/bookings/me": { body: [] },
  });
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

test("a visitor who is not logged in is taken to the login page", async () => {
  renderApp("/");

  expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "My bookings" })).not.toBeInTheDocument();
});

test("a logged-in user sees the events and the navigation", async () => {
  renderApp("/", { me: USER });

  expect(await screen.findByRole("heading", { name: "Upcoming events" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Events" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "My bookings" })).toBeInTheDocument();
  expect(screen.getByText("Asha")).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "Manage events" })).not.toBeInTheDocument();
});

test("the my bookings page opens from the navigation", async () => {
  renderApp("/", { me: USER });
  await screen.findByRole("heading", { name: "Upcoming events" });

  await userEvent.click(screen.getByRole("link", { name: "My bookings" }));

  expect(await screen.findByRole("heading", { name: "My bookings" })).toBeInTheDocument();
});

test("an administrator also gets the manage events page", async () => {
  renderApp("/", { me: ADMIN });
  await screen.findByRole("heading", { name: "Upcoming events" });

  await userEvent.click(screen.getByRole("link", { name: "Manage events" }));

  expect(await screen.findByRole("heading", { name: "Manage events" })).toBeInTheDocument();
});

test("a regular user who opens the admin address is turned away", async () => {
  renderApp("/admin", { me: USER });

  expect(await screen.findByText(/administrators only/i)).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Manage events" })).not.toBeInTheDocument();
});

test("logging out returns to the login page", async () => {
  renderApp("/", { me: USER });
  await screen.findByRole("heading", { name: "Upcoming events" });

  await userEvent.click(screen.getByRole("button", { name: "Log out" }));

  expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
});

test("a logged-in user who opens the login address is sent to the events", async () => {
  renderApp("/login", { me: USER });

  expect(await screen.findByRole("heading", { name: "Upcoming events" })).toBeInTheDocument();
});

test("an unknown address goes to the home page", async () => {
  renderApp("/nonsense", { me: USER });

  expect(await screen.findByRole("heading", { name: "Upcoming events" })).toBeInTheDocument();
});
