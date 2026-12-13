import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { makeBooking, mockApi } from "../test/mockApi.js";
import BookingsPage from "./BookingsPage.jsx";

function renderPage() {
  return render(
    <MemoryRouter>
      <BookingsPage />
    </MemoryRouter>,
  );
}

function cardFor(name) {
  return screen.getByRole("heading", { name }).closest("article");
}

test("lists my bookings with tickets, total and status", async () => {
  mockApi({
    "GET /api/bookings/me": {
      body: [makeBooking({ tickets: 3, event: { name: "Jazz Night", ticket_price: 80 } })],
    },
  });

  renderPage();

  await screen.findByRole("heading", { name: "Jazz Night" });
  const card = cardFor("Jazz Night");
  expect(within(card).getByText("3 tickets")).toBeInTheDocument();
  expect(within(card).getByText("$240.00")).toBeInTheDocument();
  expect(within(card).getByText("Confirmed")).toBeInTheDocument();
});

test("a single ticket is not pluralised", async () => {
  mockApi({ "GET /api/bookings/me": { body: [makeBooking({ tickets: 1 })] } });

  renderPage();

  expect(await screen.findByText("1 ticket")).toBeInTheDocument();
});

test("shows a message when there are no bookings yet", async () => {
  mockApi({ "GET /api/bookings/me": { body: [] } });

  renderPage();

  expect(await screen.findByText(/haven't booked anything yet/i)).toBeInTheDocument();
});

test("shows an error when the bookings cannot be loaded", async () => {
  mockApi({ "GET /api/bookings/me": { status: 500, body: { detail: "Server exploded" } } });

  renderPage();

  expect(await screen.findByRole("alert")).toHaveTextContent("Server exploded");
});

describe("cancelling", () => {
  test("cancels a booking after confirmation and shows it as cancelled", async () => {
    const booking = makeBooking({ event: { name: "Jazz Night" } });
    const { calls } = mockApi({
      "GET /api/bookings/me": { body: [booking] },
      [`POST /api/bookings/${booking.id}/cancel`]: {
        body: { ...booking, status: "cancelled", cancelled_at: "2030-02-01T10:00:00Z" },
      },
    });
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });

    await userEvent.click(within(cardFor("Jazz Night")).getByRole("button", { name: "Cancel booking" }));

    expect(await within(cardFor("Jazz Night")).findByText("Cancelled")).toBeInTheDocument();
    expect(calls.some((call) => call.method === "POST")).toBe(true);
    expect(within(cardFor("Jazz Night")).queryByRole("button", { name: "Cancel booking" })).toBeNull();
  });

  test("does nothing when the user changes their mind", async () => {
    const booking = makeBooking({ event: { name: "Jazz Night" } });
    const { calls } = mockApi({ "GET /api/bookings/me": { body: [booking] } });
    vi.spyOn(window, "confirm").mockReturnValue(false);
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });

    await userEvent.click(within(cardFor("Jazz Night")).getByRole("button", { name: "Cancel booking" }));

    expect(calls.some((call) => call.method === "POST")).toBe(false);
  });

  test("shows the server's reason when cancelling fails", async () => {
    const booking = makeBooking({ event: { name: "Jazz Night" } });
    mockApi({
      "GET /api/bookings/me": { body: [booking] },
      [`POST /api/bookings/${booking.id}/cancel`]: {
        status: 409,
        body: { detail: "Event has already started" },
      },
    });
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });

    await userEvent.click(within(cardFor("Jazz Night")).getByRole("button", { name: "Cancel booking" }));

    expect(await within(cardFor("Jazz Night")).findByRole("alert")).toHaveTextContent(
      "Event has already started",
    );
  });

  test("an already cancelled booking has no cancel button", async () => {
    mockApi({
      "GET /api/bookings/me": {
        body: [makeBooking({ status: "cancelled", event: { name: "Old Show" } })],
      },
    });

    renderPage();

    await screen.findByRole("heading", { name: "Old Show" });
    expect(screen.queryByRole("button", { name: "Cancel booking" })).not.toBeInTheDocument();
  });

  test("a booking for an event that has started cannot be cancelled", async () => {
    mockApi({
      "GET /api/bookings/me": {
        body: [makeBooking({ event: { name: "Past Show", starts_at: "2020-01-01T10:00:00Z" } })],
      },
    });

    renderPage();

    await screen.findByRole("heading", { name: "Past Show" });
    expect(screen.queryByRole("button", { name: "Cancel booking" })).not.toBeInTheDocument();
  });
});
