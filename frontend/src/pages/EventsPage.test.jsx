import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { makeEvent, mockApi } from "../test/mockApi.js";
import EventsPage from "./EventsPage.jsx";

function renderPage() {
  return render(
    <MemoryRouter>
      <EventsPage />
    </MemoryRouter>,
  );
}

test("lists upcoming events with their details", async () => {
  mockApi({
    "GET /api/events/search": {
      body: [
        makeEvent({ name: "Jazz Night", venue: "Blue Hall", ticket_price: 499.5, seats_available: 12 }),
        makeEvent({ name: "Rock Show", category: "concert" }),
      ],
    },
  });

  renderPage();

  const card = (await screen.findByRole("heading", { name: "Jazz Night" })).closest("article");
  expect(within(card).getByText("Blue Hall")).toBeInTheDocument();
  expect(within(card).getByText("$499.50")).toBeInTheDocument();
  expect(within(card).getByText("12 seats left")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Rock Show" })).toBeInTheDocument();
});

test("shows a friendly message when there are no events", async () => {
  mockApi({ "GET /api/events/search": { body: [] } });

  renderPage();

  expect(await screen.findByText(/no events found/i)).toBeInTheDocument();
});

test("shows an error when the events cannot be loaded", async () => {
  mockApi({ "GET /api/events/search": { status: 500, body: { detail: "Server exploded" } } });

  renderPage();

  expect(await screen.findByRole("alert")).toHaveTextContent("Server exploded");
});

test("searching sends only the filters that were filled in", async () => {
  const { calls } = mockApi({ "GET /api/events/search": { body: [] } });
  renderPage();
  await screen.findByText(/no events found/i);

  await userEvent.type(screen.getByLabelText("Name"), "jazz");
  await userEvent.selectOptions(screen.getByLabelText("Category"), "theatre");
  await userEvent.type(screen.getByLabelText("Max price"), "150");
  await userEvent.type(screen.getByLabelText("From"), "2031-01-01");
  await userEvent.type(screen.getByLabelText("To"), "2031-01-31");
  await userEvent.click(screen.getByRole("button", { name: "Search" }));

  const query = calls.at(-1).query;
  expect(query.get("name")).toBe("jazz");
  expect(query.get("category")).toBe("theatre");
  expect(query.get("price_max")).toBe("150");
  expect(query.get("date_from")).toBe("2031-01-01T00:00:00");
  expect(query.get("date_to")).toBe("2031-01-31T23:59:59");
  expect(query.has("venue")).toBe(false);
  expect(query.has("price_min")).toBe(false);
});

test("clearing the filters shows everything again", async () => {
  const { calls } = mockApi({ "GET /api/events/search": { body: [] } });
  renderPage();
  await screen.findByText(/no events found/i);
  await userEvent.type(screen.getByLabelText("Name"), "jazz");
  await userEvent.click(screen.getByRole("button", { name: "Search" }));

  await userEvent.click(screen.getByRole("button", { name: "Clear" }));

  expect(screen.getByLabelText("Name")).toHaveValue("");
  expect(calls.at(-1).query.has("name")).toBe(false);
});

test("a sold-out event cannot be booked", async () => {
  mockApi({ "GET /api/events/search": { body: [makeEvent({ name: "Gala", seats_available: 0 })] } });

  renderPage();

  const card = (await screen.findByRole("heading", { name: "Gala" })).closest("article");
  expect(within(card).getByText("Sold out")).toBeInTheDocument();
  expect(within(card).getByRole("button", { name: "Unavailable" })).toBeDisabled();
});

describe("booking", () => {
  async function openBooking(event, routes = {}) {
    const api = mockApi({ "GET /api/events/search": { body: [event] }, ...routes });
    renderPage();
    const card = (await screen.findByRole("heading", { name: event.name })).closest("article");
    await userEvent.click(within(card).getByRole("button", { name: "Book tickets" }));
    return { ...api, card };
  }

  test("shows the total price as the ticket count changes", async () => {
    const { card } = await openBooking(makeEvent({ ticket_price: 100, seats_available: 10 }));

    const tickets = within(card).getByLabelText("Tickets");
    await userEvent.clear(tickets);
    await userEvent.type(tickets, "3");

    expect(within(card).getByText("Total: $300.00")).toBeInTheDocument();
  });

  test("books the chosen number of tickets and confirms it", async () => {
    const event = makeEvent({ name: "Jazz Night", seats_available: 10 });
    const { calls, card } = await openBooking(event, {
      [`POST /api/events/${event.id}/book`]: { status: 201, body: { id: 7, tickets: 2 } },
    });
    const tickets = within(card).getByLabelText("Tickets");
    await userEvent.clear(tickets);
    await userEvent.type(tickets, "2");

    await userEvent.click(within(card).getByRole("button", { name: "Confirm booking" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Booked 2 tickets for Jazz Night");
    const post = calls.find((call) => call.method === "POST");
    expect(post.body).toEqual({ tickets: 2 });
    // The list is reloaded so the remaining seats are up to date.
    expect(calls.filter((call) => call.path === "/api/events/search")).toHaveLength(2);
  });

  test("shows the server's reason when booking fails", async () => {
    const event = makeEvent({ seats_available: 5 });
    const { card } = await openBooking(event, {
      [`POST /api/events/${event.id}/book`]: {
        status: 409,
        body: { detail: "Not enough seats available" },
      },
    });

    await userEvent.click(within(card).getByRole("button", { name: "Confirm booking" }));

    expect(await within(card).findByRole("alert")).toHaveTextContent("Not enough seats available");
  });

  test("cannot ask for more tickets than there are seats", async () => {
    const { calls, card } = await openBooking(makeEvent({ seats_available: 3 }));
    const tickets = within(card).getByLabelText("Tickets");
    await userEvent.clear(tickets);
    await userEvent.type(tickets, "4");

    await userEvent.click(within(card).getByRole("button", { name: "Confirm booking" }));

    expect(await within(card).findByRole("alert")).toHaveTextContent("between 1 and 3");
    expect(calls.some((call) => call.method === "POST")).toBe(false);
  });

  test("the booking form can be closed", async () => {
    const { card } = await openBooking(makeEvent());

    await userEvent.click(within(card).getByRole("button", { name: "Close" }));

    expect(within(card).queryByLabelText("Tickets")).not.toBeInTheDocument();
  });
});
